"""Hybrid retrieval over eligible products: BM25 and pgvector, fused by rank, then reranked."""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.logging import log
from app.models import Product, ProductDocument, ProductEmbedding
from app.repositories.products import catalogue_version
from app.services.query_understanding.rules import Vocabulary
from app.services.retrieval.embeddings import (
    EmbeddingProvider,
    EmbeddingUnavailable,
    get_embedding_provider,
)
from app.services.retrieval.fusion import Candidate, reciprocal_rank_fusion
from app.services.retrieval.lexical import BM25Index, title_coverage, tokenize
from app.services.retrieval.reranking import (
    get_cross_encoder,
    rerank_with_cross_encoder,
    rerank_with_features,
)

DEPTH = 100
# A product found only by meaning is kept if its similarity is this close to the best one.
# Every product has some similarity to every query, so without a limit nothing is ever excluded.
SEMANTIC_MARGIN = 0.05


@dataclass(frozen=True)
class CatalogueIndex:
    """Read-only data derived from one catalogue version."""

    version: int
    bm25: BM25Index
    titles: dict[int, str]
    overviews: dict[int, str]
    words: dict[int, frozenset[str]]
    vocabulary: Vocabulary


@dataclass
class RetrievalResult:
    candidates: list[Candidate] = field(default_factory=list)
    mode: str = "none"  # hybrid, lexical, title, or none
    notes: list[str] = field(default_factory=list)
    timings: dict[str, float] = field(default_factory=dict)


_index: CatalogueIndex | None = None
_lock = threading.Lock()


def get_index(db: Session) -> CatalogueIndex:
    """Cached until the next import. Checking the version is one small query."""
    global _index
    version = catalogue_version(db)
    with _lock:
        if _index is None or _index.version != version:
            _index = _build_index(db, version)
        return _index


def _build_index(db: Session, version: int) -> CatalogueIndex:
    products = db.execute(
        select(Product.id, Product.external_product_id, Product.title, Product.brand)
        .where(Product.is_active)
        .order_by(Product.id)
    ).all()
    documents = db.execute(
        select(ProductDocument.product_id, ProductDocument.document_type, ProductDocument.content)
        .where(ProductDocument.product_id.in_([p.id for p in products]))
        .order_by(ProductDocument.id)
    ).all()
    overviews: dict[int, str] = {}
    words: dict[int, set[str]] = {}
    for document in documents:
        if document.document_type == "overview":
            overviews.setdefault(document.product_id, document.content)
            words.setdefault(document.product_id, set()).update(tokenize(document.content))
    guides = db.scalars(
        select(ProductDocument.meta).where(ProductDocument.product_id.is_(None))
    ).all()
    terms = sorted({t for g in guides for t in g.get("terms", [])}, key=len, reverse=True)
    return CatalogueIndex(
        version,
        BM25Index((d.product_id, d.content) for d in documents),
        {p.id: p.title for p in products},
        overviews,
        {key: frozenset(value) for key, value in words.items()},
        Vocabulary(
            tuple(sorted({p.brand for p in products})),
            tuple((p.external_product_id, p.title) for p in products),
            tuple(terms),
        ),
    )


def dense_search(
    db: Session, provider: EmbeddingProvider, query: str, allowed: list[int], limit: int
) -> list[tuple[int, float]]:
    """Exact cosine search in pgvector, limited to eligible products and one model version."""
    vector = provider.embed_query(query)
    distance = func.min(ProductEmbedding.embedding.cosine_distance(vector))
    rows = db.execute(
        select(ProductDocument.product_id, distance)
        .join(ProductEmbedding, ProductEmbedding.document_id == ProductDocument.id)
        .where(
            ProductEmbedding.embedding_model == provider.model,
            ProductEmbedding.embedding_version == provider.version,
            ProductDocument.product_id.in_(allowed),
        )
        .group_by(ProductDocument.product_id)
        .order_by(distance, ProductDocument.product_id)
        .limit(limit)
    ).all()
    return [(product_id, 1 - float(d)) for product_id, d in rows]


def retrieve(db: Session, settings: Settings, query: str, allowed: list[int]) -> RetrievalResult:
    result = RetrievalResult()
    if not query.strip() or not allowed:
        return result
    index = get_index(db)
    allowed_set = set(allowed)

    # If the words name particular phones, show those phones only.
    named = [i for i in allowed if title_coverage(query, index.titles.get(i, "")) == 1.0]

    start = time.perf_counter()
    lexical = index.bm25.search(query, DEPTH, allowed_set)
    result.timings["lexical_ms"] = (time.perf_counter() - start) * 1000

    semantic: list[tuple[int, float]] = []
    start = time.perf_counter()
    provider = get_embedding_provider(settings)
    if provider is not None:
        try:
            with db.begin_nested():
                semantic = dense_search(db, provider, query, allowed, DEPTH)
        except (EmbeddingUnavailable, SQLAlchemyError) as error:
            log("dense_retrieval_failed", logging.WARNING, error=type(error).__name__)
            result.notes.append("Searching by meaning is unavailable, so I matched words only.")
    result.timings["semantic_ms"] = (time.perf_counter() - start) * 1000

    fused = reciprocal_rank_fusion([i for i, _ in lexical], [i for i, _ in semantic])
    similarity = dict(semantic)
    best = max(similarity.values(), default=0.0)
    found_by_words = {i for i, _ in lexical}
    fused = [
        c
        for c in fused
        if c.key in found_by_words or similarity.get(c.key, 0.0) >= best - SEMANTIC_MARGIN
    ]
    result.mode = "hybrid" if semantic else "lexical"
    if named:
        keep = set(named)
        fused = [c for c in fused if c.key in keep]
        result.mode = "title"
    elif fused and not lexical:
        result.notes.append(
            "No listing uses those exact words. These are the closest matches by meaning."
        )

    start = time.perf_counter()
    if settings.reranker == "cross_encoder" and fused:
        encoder = get_cross_encoder(
            settings.cross_encoder_model,
            settings.cross_encoder_revision,
            settings.model_cache_dir,
        )
        try:
            result.candidates = rerank_with_cross_encoder(
                query, fused, lambda key: index.overviews.get(key, index.titles[key]), encoder
            )
        except Exception as error:
            log("cross_encoder_failed", logging.WARNING, error=type(error).__name__)
    if not result.candidates:
        result.candidates = rerank_with_features(query, fused, index.titles.__getitem__)
    result.timings["rerank_ms"] = (time.perf_counter() - start) * 1000
    return result
