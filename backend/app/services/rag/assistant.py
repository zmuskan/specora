"""Shoppie: one message in, an updated state and an evidence-backed reply out."""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Product
from app.repositories.products import get_products
from app.schemas.state import ShoppingState
from app.services.query_understanding.interpretation import apply
from app.services.query_understanding.model import interpret_message
from app.services.rag.claims import (
    Claim,
    answer_claims,
    comparison_claims,
    recommendation_claims,
)
from app.services.rag.evidence import EvidenceSet, document_ids, find_guide
from app.services.rag.generation import Answer, compose
from app.services.rag.providers import get_generation_provider
from app.services.recommendations.engine import constraint_numbers, describe, select
from app.services.retrieval.service import get_index

DEFAULT_RESULTS = 3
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
    index = get_index(db)
    provider = get_generation_provider(settings)
    understood = interpret_message(message, index.vocabulary, state, provider)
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

    new_state = apply(understood, state)
    selection = select(db, settings, new_state)
    shown = [r.product for r in selection.ranked[: understood.limit or DEFAULT_RESULTS]][:10]
    status, lead = describe(selection, new_state, index.vocabulary.brands)
    if status == "no_results":
        lead += " I kept your requirements. Which one could change?"
    claims: list[Claim] = []
    if shown:
        documents = document_ids(db, shown)
        best = shown[0]
        lead += f" {'It is' if len(selection.ranked) == 1 else 'First is'} {best.title}."
        claims += recommendation_claims(best, new_state, evidence, documents)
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
