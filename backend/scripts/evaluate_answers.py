"""Measure hard-constraint correctness and answer grounding on the imported catalogue.

python -m scripts.evaluate_answers

No language model is involved unless one is configured, so the answer scores describe the
rule-based composer. The corruption test measures how well validation would stop a bad model.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import statistics
import time
from pathlib import Path

from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import session_factory
from app.evaluation.constraints import meets, random_constraints
from app.models import Product
from app.repositories.products import filter_products, latest_import
from app.schemas.state import ShoppingState
from app.services.catalogue.fields import BY_KEY, NOT_LISTED
from app.services.rag.assistant import respond
from app.services.rag.claims import Claim
from app.services.rag.evidence import find_guide
from app.services.rag.validation import problems
from app.services.recommendations.engine import search

QUESTIONS = {
    "supports_nfc": "does the {} have NFC?",
    "supports_5g": "does the {} have 5G?",
    "battery_mah": "what is the battery capacity of the {}?",
    "weight_g": "what is the weight of the {}?",
    "water_resistance": "what is the water resistance of the {}?",
    "price": "what is the price of the {}?",
}
# Worded without the guide's own key terms, so this tests retrieval by meaning.
GUIDE_QUESTIONS = {
    "explain how many times the screen redraws each second": "refresh-rate",
    "what is the radio used for paying at a till by holding the phone close": "nfc",
    "explain why a bigger charge number may not run longer": "battery-capacity",
    "what are the dots counted in a photo": "camera-megapixels",
    "what is the dust and splash protection code": "ip-rating",
    "what is the network generation after 4G": "5g",
    "explain the difference between working memory and space for files": "ram-storage",
    "what is the grouping of phones by chip class": "processor-tier",
}


def percent(part: int, whole: int) -> float:
    return round(100 * part / whole, 2) if whole else 0.0


def constraint_scores(db, settings, products: list[Product], rounds: int) -> dict:
    pick = random.Random(2027)  # noqa: S311
    brands = sorted({p.brand for p in products})
    shown = violations = missed = unknown_shown = eligible_total = 0
    latency = []
    for _ in range(rounds):
        constraints = random_constraints(pick, brands)
        state = ShoppingState(
            constraints=constraints,
            preferences=pick.sample(["battery", "display", "performance"], pick.randint(0, 2)),
        )
        start = time.perf_counter()
        _, selection = search(db, settings, state, page_size=12)
        latency.append((time.perf_counter() - start) * 1000)
        expected = {p.id for p in products if meets(p, constraints)}
        actual = {r.product.id for r in selection.ranked}
        shown += len(actual)
        eligible_total += len(expected)
        violations += len(actual - expected)
        missed += len(expected - actual)
    for wanted in (True, False):
        found, _, _ = filter_products(
            db, ShoppingState(constraints={"supports_nfc": wanted}).constraints
        )
        unknown_shown += sum(p.spec.supports_nfc is None for p in found)
    return {
        "random_searches": rounds,
        "products_returned": shown,
        "hard_constraint_violation_rate_percent": percent(violations, shown),
        "constraint_satisfaction_rate_percent": percent(shown - violations, shown),
        "eligible_products_missed_percent": percent(missed, eligible_total),
        "products_with_unknown_nfc": sum(p.spec.supports_nfc is None for p in products),
        "unknown_nfc_returned_for_an_nfc_requirement": unknown_shown,
        "search_latency_ms": {
            "median": round(statistics.median(latency), 1),
            "p95": round(sorted(latency)[int(0.95 * (len(latency) - 1))], 1),
        },
    }


def corrupt(claim: Claim, others: list[str]) -> dict[str, Claim]:
    """Versions of a true claim that are each wrong in one way."""
    text, ids = claim.text, claim.evidence_ids
    made = {
        "citation removed": Claim(text, ()),
        "citation to nothing": Claim(text, ("E999",)),
        "praise added": Claim(text.rstrip(".") + ", with a great camera.", ids),
        "running time added": Claim(text.rstrip(".") + " and lasts two days.", ids),
        "other phone named": Claim(f"{others[0]} is a closer match. {text}", ids),
    }
    number = re.search(r"\d[\d,]{2,}", text)
    if number:
        wrong = str(int(number.group(0).replace(",", "")) + 7)
        made["number changed"] = Claim(text.replace(number.group(0), wrong, 1), ids)
    if " has " in text:
        made["yes changed to no"] = Claim(text.replace(" has ", " does not have ", 1), ids)
    elif " does not have " in text:
        made["no changed to yes"] = Claim(text.replace(" does not have ", " has ", 1), ids)
    return made


def answer_scores(db, settings, products: list[Product], sample: int) -> dict:
    pick = random.Random(7)  # noqa: S311
    titles = [p.title for p in products]
    unique = [p for p in products if titles.count(p.title) == 1]
    answered = pick.sample(unique, min(sample, len(unique)))
    claims_total = cited = unsupported = expected_total = expected_found = evidence_total = 0
    missing_total = missing_admitted = 0
    attempts: dict[str, list[int]] = {}
    false_rejections = 0
    for product in answered:
        for key, question in QUESTIONS.items():
            reply = respond(db, settings, question.format(product.title), ShoppingState())
            used = {i for c in reply.answer.claims for i in c.evidence_ids}
            evidence = [e for e in reply.evidence.items if e.id in used]
            wanted = (product.external_product_id, key)
            evidence_total += len(evidence)
            right = [e for e in evidence if (e.product_id, e.field) == wanted]
            expected_total += 1
            expected_found += bool(right)
            truth = BY_KEY[key].display(product)
            if truth == NOT_LISTED:
                missing_total += 1
                missing_admitted += "does not list" in reply.answer.text
            for claim in reply.answer.claims:
                claims_total += 1
                ids = {e.id for e in reply.evidence.items}
                cited += bool(claim.evidence_ids) and set(claim.evidence_ids) <= ids
                # Independent of validation.py: compare each number with the stored value.
                body = claim.text.replace(product.title, "").replace("5G", "")
                numbers = re.findall(r"\d[\d,.]*\d|\d", body)
                unsupported += any(n not in truth for n in numbers)
                false_rejections += bool(problems(claim, evidence, (), titles))
                others = [t for t in titles if t != product.title]
                for kind, bad in corrupt(claim, pick.sample(others, 1)).items():
                    caught = bool(problems(bad, evidence, (), titles))
                    attempts.setdefault(kind, []).append(caught)
    guides = sum(
        (g := find_guide(db, settings, q)) is not None
        and g.source_reference == f"specora-guide:{key}"
        for q, key in GUIDE_QUESTIONS.items()
    )
    return {
        "composer": settings.generation_model or "rules (no language model)",
        "questions": expected_total,
        "claims": claims_total,
        "evidence_precision_percent": percent(expected_found, evidence_total),
        "evidence_recall_percent": percent(expected_found, expected_total),
        "citation_coverage_percent": percent(cited, claims_total),
        "unsupported_claim_rate_percent": percent(unsupported, claims_total),
        "missing_value_questions": missing_total,
        "missing_value_admitted_percent": percent(missing_admitted, missing_total),
        "guide_questions_right": f"{guides} of {len(GUIDE_QUESTIONS)}",
        "validation": {
            "true_claims_wrongly_rejected": false_rejections,
            "corrupted_claims_caught": {
                kind: f"{sum(v)} of {len(v)}" for kind, v in sorted(attempts.items())
            },
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=1000)
    parser.add_argument("--products", type=int, default=60)
    parser.add_argument("--out", type=Path, default=Path("../docs/evaluation/answers.json"))
    args = parser.parse_args()
    settings = get_settings()
    with session_factory()() as db:
        info = latest_import(db)
        if info is None:
            raise SystemExit("Import a catalogue first.")
        products = list(db.scalars(select(Product).where(Product.is_active)).unique())
        if any(p.category != "phones" for p in products):
            raise SystemExit(
                "This measures the phone rules. Use a database that holds only phones."
            )
        report = {
            "catalogue_source": info.source,
            "products": len(products),
            "constraints": constraint_scores(db, settings, products, args.rounds),
            "answers": answer_scores(db, settings, products, args.products),
        }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
