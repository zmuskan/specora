"""Shoppie: one message in, an updated state and an evidence-backed reply out."""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Product
from app.repositories.products import get_products, related_products
from app.schemas.state import ShoppingState
from app.services.query_understanding.interpretation import Interpretation, apply
from app.services.query_understanding.model import interpret_message
from app.services.rag.claims import (
    Claim,
    answer_claims,
    comparison_claims,
    recommendation_claims,
)
from app.services.rag.evidence import EvidenceSet, document_ids, find_guide
from app.services.rag.generation import Answer, compose
from app.services.rag.providers import GenerationProvider, get_generation_provider
from app.services.recommendations.engine import constraint_numbers, describe, select
from app.services.retrieval.service import get_index

DEFAULT_RESULTS = 3
MODEL_UNAVAILABLE = (
    "The optional language model isn't answering, so I worded this straight from the catalogue. "
    "The facts are the same."
)
GREETING = (
    "Hi, I'm Shoppie. Tell me your budget, a must-have feature, or what you'll use the phone for, "
    "and I'll narrow the catalogue down."
)


@dataclass
class Reply:
    intent: str
    answer: Answer
    state: ShoppingState
    evidence: EvidenceSet = field(default_factory=EvidenceSet)
    lead: str = ""  # shop message with no product facts in it, so it needs no citation
    products: list[Product] = field(default_factory=list)
    total: int | None = None
    compare_ids: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    interpreter: str = "rules"


def respond(db: Session, settings: Settings, message: str, state: ShoppingState) -> Reply:
    provider = get_generation_provider(settings)
    understood = interpret_message(message, get_index(db).vocabulary, state, provider)
    # A model that just failed is not asked again, so the shopper waits for it once at most.
    usable = None if understood.model_failed else provider
    reply = _answer(db, settings, message, state, understood, usable)
    if understood.model_failed or reply.answer.model_failed:
        reply.notes = [*reply.notes, MODEL_UNAVAILABLE]
    return reply


def _answer(
    db: Session,
    settings: Settings,
    message: str,
    state: ShoppingState,
    understood: Interpretation,
    provider: GenerationProvider | None,
) -> Reply:
    index = get_index(db)
    intent = understood.intent

    def simple(text: str, new_state: ShoppingState = state) -> Reply:
        return Reply(
            intent,
            Answer(),
            new_state,
            lead=text,
            interpreter=understood.interpreter,
            notes=understood.notes,
        )

    if intent == "greeting":
        return simple(GREETING)
    if intent == "thanks":
        return simple("You're welcome. Tell me if you'd like to change anything.")
    if intent == "reset":
        return simple("I cleared your requirements. What are you looking for?", ShoppingState())
    if intent == "clarify":
        # Keep what was understood, and ask only about the rest.
        return simple(understood.clarification or GREETING, apply(understood, state))

    evidence = EvidenceSet()
    if intent == "guide_question":
        guide = find_guide(db, settings, message)
        if guide is None:
            return simple("I don't have a guide on that. I can look up any phone in the catalogue.")
        fact = evidence.guide(guide)
        text = guide.content.removeprefix(f"{guide.meta['title']}. ")
        answer = compose(message, [Claim(text, (fact.id,))], evidence, None)
        return Reply(intent, answer, state, evidence, interpreter=understood.interpreter)

    if intent in ("compare", "product_question", "explain"):
        products = get_products(db, understood.product_ids)
        if not products or (intent == "compare" and len(products) < 2):
            return simple("I can't find those phones in the catalogue any more.")
        documents = document_ids(db, products)
        if intent == "compare":
            claims = comparison_claims(products, evidence, documents, understood.fields)
        elif intent == "explain":
            claims = recommendation_claims(products[0], state, evidence, documents)
        else:
            claims = answer_claims(products, understood.fields, evidence, documents)
        answer = compose(
            message, claims, evidence, provider, constraint_numbers(state), index.titles.values()
        )
        ids = [p.external_product_id for p in products]
        lead = "" if answer.claims else "Those phones list the same values for what you asked."
        return Reply(
            intent,
            answer,
            state.model_copy(update={"last_results": ids}),
            evidence,
            lead,
            products,
            compare_ids=ids if intent == "compare" else [],
            interpreter=understood.interpreter,
        )

    if intent == "similar":
        named = get_products(db, understood.product_ids)
        if not named:
            return simple("I can't find that phone in the catalogue any more.")
        wanted = named[0]
        found = related_products(db, wanted, DEFAULT_RESULTS, understood.cheaper, state.constraints)
        kind = "cheaper" if understood.cheaper else "similarly priced"
        if not found:
            return simple(
                f"I found no {kind} phone in stock to suggest in place of the {wanted.title}."
                + (" Your other requirements still apply." if state.constraints.active() else "")
            )
        claims = comparison_claims(
            [wanted, *found[:2]],
            evidence,
            document_ids(db, [wanted, *found[:2]]),
            ("price", "storage_gb", "battery_mah", "weight_g"),
        )
        answer = compose(
            message, claims, evidence, provider, constraint_numbers(state), index.titles.values()
        )
        ids = [p.external_product_id for p in found]
        return Reply(
            intent,
            answer,
            state.model_copy(update={"last_results": ids}),
            evidence,
            f"In place of the {wanted.title}, consider {' or '.join(p.title for p in found[:2])}.",
            found,
            compare_ids=[wanted.external_product_id, *ids[:2]],
            interpreter=understood.interpreter,
        )

    new_state = apply(understood, state)
    selection = select(db, settings, new_state)
    shown = [r.product for r in selection.ranked[: understood.limit or DEFAULT_RESULTS]][:10]
    status, lead = describe(selection, new_state, index.vocabulary.brands)
    if status == "no_results":
        lead += " I kept your requirements. Which one could change?"
    claims: list[Claim] = []
    if shown:
        documents = document_ids(db, shown)
        if understood.cheaper:
            lead += _nothing_cheaper(db, state, shown)
        best = shown[0]
        lead += f" {'It is' if len(selection.ranked) == 1 else 'First is'} {best.title}."
        claims += recommendation_claims(best, new_state, evidence, documents)
        if best.availability != "in_stock":
            fact = evidence.fact(best, "availability", documents)
            claims.append(Claim(f"{best.title}: {fact.label} {fact.value}.", (fact.id,)))
        if len(shown) > 1:
            claims += comparison_claims(shown[:3], evidence, documents, ("price",))
    answer = compose(
        message, claims, evidence, provider, constraint_numbers(new_state), index.titles.values()
    )
    new_state = new_state.model_copy(
        update={"last_results": [p.external_product_id for p in shown]}
    )
    return Reply(
        intent,
        answer,
        new_state,
        evidence,
        lead,
        shown,
        len(selection.ranked),
        [],
        [*understood.notes, *selection.retrieval.notes],
        understood.interpreter,
    )


def _nothing_cheaper(db: Session, before: ShoppingState, shown: list[Product]) -> str:
    """Say so when "cheaper" found nothing below the phones already on the table."""
    earlier = [p.price for p in get_products(db, before.last_results) if p.price is not None]
    if not earlier or shown[0].price is None or shown[0].price < min(earlier):
        return ""
    return " None costs less than the ones you have seen, so a requirement would have to change."
