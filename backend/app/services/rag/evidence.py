"""Evidence: one catalogue fact about one product, with where it came from."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Product, ProductDocument
from app.services.catalogue.fields import BY_KEY, NOT_LISTED
from app.services.ingestion.documents import COMPATIBILITY, GUIDE, OVERVIEW, SPECIFICATIONS
from app.services.retrieval.embeddings import EmbeddingUnavailable, get_embedding_provider
from app.services.retrieval.lexical import tokenize

MAX_POINTS = 2


def source_record(product: Product) -> str:
    row = f", row {product.source_row}" if product.source_row is not None else ""
    return f"{product.external_product_id}{row}"


def _end(point: str) -> str:
    return point if point[-1] in ".!?" else f"{point}."


@dataclass(frozen=True)
class Evidence:
    id: str
    field: str
    label: str
    value: str
    source: str
    source_record: str
    product_id: str | None = None
    product_name: str | None = None
    document_id: int | None = None

    @property
    def listed(self) -> bool:
        return self.value != NOT_LISTED


@dataclass
class EvidenceSet:
    """Collects evidence once per fact and hands out the ids that claims cite."""

    items: list[Evidence] = field(default_factory=list)

    def _add(self, **values) -> Evidence:
        for item in self.items:
            if (item.source_record, item.field) == (values["source_record"], values["field"]):
                return item
        item = Evidence(id=f"E{len(self.items) + 1}", **values)
        self.items.append(item)
        return item

    def fact(self, product: Product, key: str, documents: dict[tuple[int, str], int]) -> Evidence:
        name = BY_KEY[key]
        return self._add(
            field=key,
            label=name.label,
            value=name.display(product),
            source=product.source,
            source_record=source_record(product),
            product_id=product.external_product_id,
            product_name=product.title,
            document_id=documents.get(
                (product.id, COMPATIBILITY if key == "compatible_with" else SPECIFICATIONS)
            ),
        )

    def features(
        self,
        product: Product,
        documents: dict[tuple[int, str], int],
        words: Collection[str] = (),
    ) -> Evidence:
        """The listing's own words. From a long listing, only the points that use these words."""
        points = [p.strip() for p in (product.description or "").split("\n") if p.strip()]
        if len(points) > 1 and words:
            ranked = sorted(points, key=lambda p: -len(set(words) & set(tokenize(p))))
            best = ranked[: MAX_POINTS if len(set(words) & set(tokenize(ranked[1]))) else 1]
            points = [p for p in points if p in best]
        return self._add(
            field="description",
            label="Key features",
            value=" ".join(_end(p) for p in points)
            if len(points) > 1
            else (points or [NOT_LISTED])[0],
            source=product.source,
            source_record=source_record(product),
            product_id=product.external_product_id,
            product_name=product.title,
            document_id=documents.get((product.id, OVERVIEW)),
        )

    def guide(self, document: ProductDocument) -> Evidence:
        return self._add(
            field="guide",
            label=document.meta["title"],
            value=document.content,
            source=document.source,
            source_record=document.meta["basis"],
            document_id=document.id,
        )


def document_ids(db: Session, products: Iterable[Product]) -> dict[tuple[int, str], int]:
    """The documents that hold each product's facts, so a citation points at a stored record."""
    rows = db.execute(
        select(ProductDocument.product_id, ProductDocument.document_type, ProductDocument.id)
        .where(ProductDocument.product_id.in_([p.id for p in products]))
        .order_by(ProductDocument.chunk_index.desc())
    ).all()
    return {(product_id, kind): identifier for product_id, kind, identifier in rows}


def find_guide(db: Session, settings: Settings, question: str) -> ProductDocument | None:
    """Retrieve the guide for a "what does this mean" question: by term first, then by meaning."""
    guides: Sequence[ProductDocument] = db.scalars(
        select(ProductDocument)
        .where(ProductDocument.document_type == GUIDE)
        .order_by(ProductDocument.id)
    ).all()
    words = f" {' '.join(tokenize(question))} "
    best = max(
        guides,
        default=None,
        key=lambda g: max(
            (len(t) for t in g.meta["terms"] if f" {' '.join(tokenize(t))} " in words), default=0
        ),
    )
    if best and any(f" {' '.join(tokenize(t))} " in words for t in best.meta["terms"]):
        return best
    provider = get_embedding_provider(settings)
    if provider is None or not guides:
        return None
    try:
        query = provider.embed_query(question)
        scores = provider.embed_documents([g.content for g in guides]) @ query
    except EmbeddingUnavailable:
        return None
    return guides[int(scores.argmax())] if scores.max() >= 0.6 else None
