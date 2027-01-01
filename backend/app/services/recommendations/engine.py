"""The recommendation pipeline.

state -> SQL requirements -> retrieval among eligible phones -> ranking -> evidence.
A language model has no part in eligibility or order.
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.logging import log
from app.models import Product
from app.repositories.products import FilterStep, filter_products
from app.schemas.api import (
    FilterStepItem,
    RecommendedProduct,
    RetrievalTrace,
    SearchResponse,
)
from app.schemas.state import ShoppingState
from app.services.catalogue.presenter import card, grounded
from app.services.rag.claims import recommendation_claims
from app.services.rag.evidence import EvidenceSet, document_ids
from app.services.rag.generation import compose
from app.services.ranking.preferences import preference_scores
from app.services.retrieval.fusion import Candidate
from app.services.retrieval.lexical import tokenize
from app.services.retrieval.service import RetrievalResult, get_index, retrieve

# When a request has both words and preferences, how much the words count.
RELEVANCE_WEIGHT = 0.6

SORT_FIELDS = {
    "price_low": ("price", False),
    "price_high": ("price", True),
    "battery_high": ("battery_mah", True),
    "weight_low": ("weight_g", False),
    "display_high": ("refresh_rate", True),
}


@dataclass
class Ranked:
    product: Product
    score: float
    preference: float
    candidate: Candidate | None


@dataclass
class Selection:
    ranked: list[Ranked]
    catalogue_size: int
    steps: list[FilterStep]
    retrieval: RetrievalResult


def _price(product: Product) -> float:
    return float(product.price) if product.price is not None else float("inf")


def rank(
    products: Sequence[Product], state: ShoppingState, retrieval: RetrievalResult | None
) -> list[Ranked]:
    """Same order as the prototype when there is no search text: preference, then lower price.

    One difference: phones listed as out of stock come after the rest, so the first
    recommendation is one a shopper could choose.
    """
    candidates = {c.key: c for c in retrieval.candidates} if retrieval else {}
    preferences = preference_scores(products, state.preferences)
    top_preference = max(preferences, default=0.0)
    ranked = []
    for product, preference in zip(products, preferences, strict=True):
        candidate = candidates.get(product.id)
        share = preference / top_preference if top_preference else 0.0
        if candidate is None:
            score = share
        elif top_preference:
            score = RELEVANCE_WEIGHT * candidate.rerank_score + (1 - RELEVANCE_WEIGHT) * share
        else:
            score = candidate.rerank_score
        ranked.append(Ranked(product, round(score, 6), preference, candidate))

    if state.sort_by in SORT_FIELDS:
        name, descending = SORT_FIELDS[state.sort_by]

        def sort_key(item: Ranked):
            owner = item.product if name == "price" else item.product.spec
            value = getattr(owner, name)
            if value is None:
                return (1, 0.0, -item.score, item.product.id)  # unknown values go last
            number = float(value)
            return (0, -number if descending else number, -item.score, item.product.id)

        return sorted(ranked, key=sort_key)
    return sorted(
        ranked,
        key=lambda r: (
            r.product.availability == "out_of_stock",
            -r.score,
            _price(r.product),
            r.product.id,
        ),
    )


def select(db: Session, settings: Settings, state: ShoppingState) -> Selection:
    start = time.perf_counter()
    eligible, size, steps = filter_products(db, state.constraints)
    filter_ms = (time.perf_counter() - start) * 1000
    retrieval = RetrievalResult()
    if state.search_text and eligible:
        retrieval = retrieve(db, settings, state.search_text, [p.id for p in eligible])
        matched = {c.key for c in retrieval.candidates}
        products = [p for p in eligible if p.id in matched]
    else:
        products = eligible
    ranked = rank(products, state, retrieval if retrieval.candidates else None)
    log(
        "search",
        eligible=len(eligible),
        matched=len(products),
        catalogue=size,
        mode=retrieval.mode,
        filter_ms=round(filter_ms, 1),
        **{k: round(v, 1) for k, v in retrieval.timings.items()},
        total_ms=round((time.perf_counter() - start) * 1000, 1),
    )
    return Selection(ranked, size, steps, retrieval)


def constraint_numbers(state: ShoppingState) -> set[float]:
    return {
        float(v)
        for v in state.constraints.active().values()
        if isinstance(v, int) and not isinstance(v, bool)
    }


def describe(selection: Selection, state: ShoppingState, brands: Sequence[str]) -> tuple[str, str]:
    """The result status and a sentence about it. `brands` is every brand the shop lists."""
    total = len(selection.ranked)
    if total:
        noun = "phone" if total == 1 else "phones"
        return "success", f"{total} {noun} match{'es' if total == 1 else ''} your search."
    wanted = state.constraints.brands_include
    if wanted and not {b.lower() for b in wanted} & {b.lower() for b in brands}:
        return "no_results", f"This catalogue has no {' or '.join(wanted)} phones."
    for step in selection.steps:
        if step.after == 0 and step.before > 0:
            unknown = (
                f" {step.unknown} of them {'does' if step.unknown == 1 else 'do'} not list it."
                if step.unknown
                else ""
            )
            return "no_results", (
                f'No phone meets every requirement. "{step.label}" ruled out the last '
                f"{step.before}.{unknown}"
            )
    return "no_results", "No phone matches that search."


def search(
    db: Session,
    settings: Settings,
    state: ShoppingState,
    page: int = 1,
    page_size: int = 12,
    notes: Sequence[str] = (),
    interpreter: str = "rules",
) -> tuple[SearchResponse, Selection]:
    selection = select(db, settings, state)
    start = (page - 1) * page_size
    shown = selection.ranked[start : start + page_size]
    documents = document_ids(db, [r.product for r in shown])
    index = get_index(db)
    titles = index.titles.values()
    query_words = set(tokenize(state.search_text))
    numbers = constraint_numbers(state)

    items = []
    for entry in shown:
        evidence = EvidenceSet()
        words = sorted(query_words & index.words.get(entry.product.id, frozenset()))
        named = set(tokenize(entry.product.title))
        claims = recommendation_claims(
            entry.product, state, evidence, documents, [w for w in words if w not in named]
        )
        answer = compose("", claims, evidence, None, numbers, titles)
        candidate = entry.candidate
        items.append(
            RecommendedProduct(
                product=card(entry.product),
                answer=grounded(answer, evidence),
                ranking_score=entry.score,
                preference_score=entry.preference,
                retrieval=RetrievalTrace(
                    lexical_rank=candidate.lexical_rank,
                    semantic_rank=candidate.semantic_rank,
                    fusion_score=round(candidate.fusion_score, 6),
                    rerank_score=round(candidate.rerank_score, 6),
                    matched_words=words,
                )
                if candidate
                else None,
            )
        )
    status, message = describe(selection, state, index.vocabulary.brands)
    return SearchResponse(
        status=status,
        message=message,
        state=state,
        filters=[
            FilterStepItem(
                key=s.key,
                label=s.label,
                before=s.before,
                after=s.after,
                removed=s.removed,
                unknown=s.unknown,
            )
            for s in selection.steps
        ],
        catalogue_size=selection.catalogue_size,
        total=len(selection.ranked),
        page=page,
        page_size=page_size,
        items=items,
        retrieval_mode=selection.retrieval.mode,
        notes=[*notes, *selection.retrieval.notes],
        interpreter=interpreter,
    ), selection
