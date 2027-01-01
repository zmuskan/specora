"""The recommendation pipeline.

state -> SQL requirements -> retrieval among eligible products -> ranking -> evidence.
A language model has no part in eligibility or order.
"""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.logging import log
from app.repositories.products import FilterStep, filter_ids, load_products
from app.schemas.api import (
    FilterStepItem,
    RecommendedProduct,
    Relaxed,
    RetrievalTrace,
    SearchResponse,
)
from app.schemas.state import Constraints, ShoppingState
from app.services.catalogue.fields import BY_KEY, Facts
from app.services.catalogue.kinds import BY_KIND
from app.services.catalogue.presenter import card, grounded
from app.services.catalogue.taxonomy import plural_for
from app.services.rag.claims import recommendation_claims
from app.services.rag.evidence import EvidenceSet, document_ids
from app.services.rag.generation import compose
from app.services.ranking.preferences import BATTERY, WEIGHT, preference_scores
from app.services.retrieval.fusion import Candidate
from app.services.retrieval.lexical import title_coverage, tokenize
from app.services.retrieval.service import CatalogueIndex, RetrievalResult, get_index, retrieve

# When a request has both words and preferences, how much the words count.
RELEVANCE_WEIGHT = 0.6

# Facts to sort by, and whether the largest comes first. The first fact any result lists is used.
SORT_FIELDS: dict[str, tuple[tuple[str, ...], bool]] = {
    "price_low": (("price",), False),
    "price_high": (("price",), True),
    "battery_high": (BATTERY, True),
    "weight_low": (WEIGHT, False),
    "display_high": (("refresh_rate",), True),
    "capacity_high": (("capacity_l",), True),
    "power_high": (("power_w",), True),
    "width_low": (("width_cm",), False),
}
SORT_NAMES = {
    "price_low": "a price",
    "price_high": "a price",
    "battery_high": "a battery figure",
    "weight_low": "a weight",
    "display_high": "a refresh rate",
    "capacity_high": "a capacity",
    "power_high": "a power figure",
    "width_low": "a width",
}


@dataclass
class Ranked:
    product: Facts
    score: float
    preference: float
    candidate: Candidate | None


@dataclass
class Selection:
    ranked: list[Ranked]
    catalogue_size: int
    steps: list[FilterStep]
    retrieval: RetrievalResult
    blockers: list[FilterStep] = field(default_factory=list)
    relaxed: Relaxed | None = None
    notes: list[str] = field(default_factory=list)


def _price(product: Facts) -> float:
    return float(product.price) if product.price is not None else float("inf")


def rank(
    products: Sequence[Facts],
    state: ShoppingState,
    retrieval: RetrievalResult | None,
    browse: Mapping[int, int] | None = None,
    named: Mapping[int, float] | None = None,
) -> list[Ranked]:
    """Same order as the prototype when there is no search text: preference, then lower price.

    One difference: products listed as out of stock come after the rest, so the first
    recommendation is one a shopper could choose. `browse` settles ties for products that have
    neither a score nor a price. `named` is how much of the shopper's own name for the kind is in
    each title, so "computer table" puts computer tables before other desks.
    """
    candidates = {c.key: c for c in retrieval.candidates} if retrieval else {}
    preferences = preference_scores(products, state.preferences)
    top_preference = max(preferences, default=0.0)
    place = browse or {}
    named = named or {}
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
        keys, descending = SORT_FIELDS[state.sort_by]
        name = sort_fact(products, keys)

        def sort_key(item: Ranked):
            value = BY_KEY[name].value(item.product)
            if value is None:
                return (
                    1,
                    0.0,
                    -item.score,
                    place.get(item.product.id, 0),
                    item.product.id,
                )  # unknown values go last
            number = float(value)
            return (0, -number if descending else number, -item.score, 0, item.product.id)

        return sorted(ranked, key=sort_key)
    return sorted(
        ranked,
        key=lambda r: (
            r.product.availability == "out_of_stock",
            -r.score,
            -named.get(r.product.id, 0.0),
            _price(r.product),
            place.get(r.product.id, 0),
            r.product.id,
        ),
    )


def sort_fact(products: Sequence[Facts], keys: Sequence[str]) -> str:
    """Hours and milliampere-hours are never mixed: one fact orders the whole list."""
    return next((k for k in keys if any(BY_KEY[k].value(p) is not None for p in products)), keys[0])


def _sort_notes(products: Sequence[Facts], state: ShoppingState) -> list[str]:
    """Say so when a list cannot be put in the order asked for, or only partly."""
    if state.sort_by not in SORT_FIELDS or not products:
        return []
    fact = BY_KEY[sort_fact(products, SORT_FIELDS[state.sort_by][0])]
    listed = sum(fact.value(p) is not None for p in products)
    name = SORT_NAMES[state.sort_by]
    if not listed:
        return [f"None of these lists {name}, so I can't sort by it. They are in the usual order."]
    if listed < len(products):
        return [f"{listed:,} of {len(products):,} list {name}. The rest come after them."]
    return []


def select(db: Session, settings: Settings, state: ShoppingState) -> Selection:
    start = time.perf_counter()
    index = get_index(db)
    eligible, size, steps = filter_ids(db, state.constraints)
    filter_ms = (time.perf_counter() - start) * 1000
    retrieval = RetrievalResult()
    if state.search_text and eligible:
        retrieval = retrieve(db, settings, state.search_text, eligible)
        matched = {c.key for c in retrieval.candidates}
        products = [index.facts[i] for i in eligible if i in matched]
    else:
        products = [index.facts[i] for i in eligible if i in index.facts]
    named = (
        {p.id: title_coverage(state.kind_words, index.title_words[p.id]) for p in products}
        if state.kind_words and not retrieval.candidates
        else None
    )
    ranked = rank(products, state, retrieval if retrieval.candidates else None, index.browse, named)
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
    blockers, relaxed = ([], None) if eligible else _blockers(db, state, steps)
    notes = _sort_notes(products, state)
    return Selection(ranked, size, steps, retrieval, blockers, relaxed, notes)


def constraint_numbers(state: ShoppingState) -> set[float]:
    """Numbers the shopper gave, which an answer may repeat."""
    constraints = state.constraints
    numbers = {
        float(v)
        for v in constraints.active().values()
        if isinstance(v, int) and not isinstance(v, bool)
    }
    numbers |= {float(v[2:]) for v in constraints.attributes.values() if v[:2] in (">=", "<=")}
    return numbers


def nouns(state: ShoppingState, index: CatalogueIndex) -> tuple[str, str]:
    """What to call the things being searched, one and many: "kettle" and "kettles"."""
    constraints = state.constraints
    if len(constraints.kinds) == 1:
        kind = BY_KIND[constraints.kinds[0]]
        return kind.noun, kind.plural
    shelves = constraints.shelves() or list(index.categories)
    return plural_for(shelves) if not constraints.kinds else ("product", "products")


def describe(selection: Selection, state: ShoppingState, index: CatalogueIndex) -> tuple[str, str]:
    """The result status and a sentence about it."""
    total = len(selection.ranked)
    one, many = nouns(state, index)
    if total:
        verb = "matches" if total == 1 else "match"
        return "success", f"{total:,} {one if total == 1 else many} {verb} your search."
    wanted = state.constraints.brands_include
    if wanted and not {b.lower() for b in wanted} & {b.lower() for b in index.vocabulary.brands}:
        return "no_results", f"This catalogue has no {' or '.join(wanted)} {many}."
    if not selection.blockers:
        return "no_results", f"No {one} matches that search."
    first = selection.blockers[0]
    if first.key in ("kinds", "categories"):
        asked = (
            first.label if first.label[:2].isupper() else first.label[0].lower() + first.label[1:]
        )
        return "no_results", f"This catalogue has no {asked}."
    stocked = next((s.after for s in selection.steps if s.key in ("kinds", "categories")), None)
    left = "" if first.before == (stocked or selection.catalogue_size) else " left"
    return "no_results", " ".join(_blocked(s, one, many, left) for s in selection.blockers)


def _blocked(step: FilterStep, one: str, many: str, left: str) -> str:
    """Why one requirement left nothing: the value is not listed, or it does not fit."""
    if step.unknown == step.before:
        budget = step.key in ("max_price", "min_price")
        what = PLAIN_LABELS.get(step.key, step.label.split(":")[0])
        so = "so I can't check your budget" if budget else "so none can be shown to meet it"
        whom = "The only one" if step.before == 1 else f"None of the {step.before:,} {many}{left}"
        return f"{whom} {'does not list' if step.before == 1 else 'lists'} {what}, {so}."
    unknown = (
        f" {step.unknown:,} of them {'does' if step.unknown == 1 else 'do'} not list it."
        if step.unknown
        else ""
    )
    return (
        f'No {one} meets every requirement. "{step.label}" ruled out the last '
        f"{step.before:,}.{unknown}"
    )


PLAIN_LABELS = {
    "in_stock": "whether it is in stock",
    "max_price": "a price",
    "min_price": "a price",
    "supports_5g": "5G",
    "supports_nfc": "NFC",
}


def without(constraints: Constraints, keys: Sequence[str]) -> Constraints:
    """The same requirements with some dropped, by constraint name or attribute name."""
    values = constraints.model_dump()
    for key in keys:
        if key in values["attributes"]:
            del values["attributes"][key]
        elif key in values:
            values[key] = [] if isinstance(values[key], list) else None
    return Constraints(**values)


def _blockers(
    db: Session, state: ShoppingState, steps: list[FilterStep]
) -> tuple[list[FilterStep], Relaxed | None]:
    """Each requirement that leaves nothing, and how many would fit if they were all dropped.

    Dropping them is only offered. A requirement stays until the shopper removes it.
    """
    found: list[FilterStep] = []
    constraints = state.constraints
    while blocker := next((s for s in steps if s.before and not s.after), None):
        found.append(blocker)
        if blocker.key in ("kinds", "categories", "brands_include"):
            return found, None
        constraints = without(constraints, [blocker.key])
        ids, _, steps = filter_ids(db, constraints)
        if ids:
            keys = [s.key for s in found]
            return found, Relaxed(keys=keys, labels=[s.label for s in found], total=len(ids))
    return found, None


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
    full = {p.id: p for p in load_products(db, [r.product.id for r in shown])}
    documents = document_ids(db, full.values())
    index = get_index(db)
    query_words = set(tokenize(state.search_text))
    numbers = constraint_numbers(state)

    asked = [
        key
        for key in (*SORT_FIELDS.get(state.sort_by, ((),))[0], *state.constraints.attributes)
        if key in BY_KEY and BY_KEY[key].attribute
    ]
    items = []
    for entry in shown:
        product = full[entry.product.id]
        evidence = EvidenceSet()
        words = sorted(query_words & index.words.get(entry.product.id, frozenset()))
        named = set(tokenize(entry.product.title))
        claims = recommendation_claims(
            product, state, evidence, documents, [w for w in words if w not in named]
        )
        answer = compose("", claims, evidence, None, numbers, index.names)
        candidate = entry.candidate
        items.append(
            RecommendedProduct(
                product=card(product, asked),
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
    status, message = describe(selection, state, index)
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
        relaxed=selection.relaxed,
        retrieval_mode=selection.retrieval.mode,
        notes=[*notes, *selection.retrieval.notes, *selection.notes],
        interpreter=interpreter,
    ), selection
