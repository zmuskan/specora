"""Measure search, requirements, sorting, answers and conversations by category.

python -m scripts.evaluate_catalogue

Relevance comes from the sellers' own search keywords, which the shop never indexes. A keyword that
3 to 60 products of mostly one category carry becomes a query, and those products are its answers.
Sellers did not tag every fitting product, so the scores are for comparing systems and categories.
They are not the share of useful results a shopper would see.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import statistics
import time
from collections import Counter, defaultdict
from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import session_factory
from app.evaluation.constraints import meets_attributes, random_attributes
from app.evaluation.metrics import bootstrap_interval, ndcg_at, recall_at, reciprocal_rank_at
from app.models import Product, ProductSourceRecord
from app.schemas.state import Constraints, ShoppingState
from app.services.catalogue.fields import BY_KEY
from app.services.catalogue.sources import DEMO_SOURCE
from app.services.catalogue.taxonomy import BY_CATEGORY
from app.services.query_understanding.interpretation import apply
from app.services.query_understanding.rules import interpret
from app.services.rag.assistant import respond
from app.services.rag.claims import Claim
from app.services.rag.validation import problems
from app.services.recommendations.engine import SORT_FIELDS, constraint_numbers
from app.services.recommendations.engine import select as choose
from app.services.retrieval.embeddings import get_embedding_provider
from app.services.retrieval.fusion import reciprocal_rank_fusion
from app.services.retrieval.reranking import rerank_with_features
from app.services.retrieval.service import dense_search, get_index

DEPTH = 100
SEED = 2027
QUERY = re.compile(r"[a-z0-9 .'\"-]+")
SYSTEMS = ("keywords", "meaning", "hybrid", "hybrid_reranked", "shop")
METRICS = ("recall@10", "mrr@10", "ndcg@10", "right_category@10")

# What each message must leave behind: kinds, attributes, highest price, sort order.
CONVERSATIONS = (
    ("headphones", (
        ("Find headphones under ₹8,000 with noise cancelling", ["headphones"], {"noise_cancelling": "yes"}, 8000, None),
        ("remove my budget", ["headphones"], {"noise_cancelling": "yes"}, None, None),
        ("sort by lightest", ["headphones"], {"noise_cancelling": "yes"}, None, "weight_low"),
    )),
    ("speakers", (
        ("bluetooth speakers", ["speaker"], {"bluetooth": "yes"}, None, None),
        ("compare the first two", ["speaker"], {"bluetooth": "yes"}, None, None),
        ("only waterproof ones", ["speaker"], {"bluetooth": "yes", "water_resistant": "yes"}, None, None),
    )),
    ("kitchen-appliances", (
        ("Find a coffee machine for a small kitchen", ["coffee-maker"], {}, None, None),
        ("in black", ["coffee-maker"], {"colour": "Black"}, None, None),
        ("which one is lighter?", ["coffee-maker"], {"colour": "Black"}, None, None),
        ("show me kettles instead", ["kettle"], {"colour": "Black"}, None, None),
    )),
    ("seating", (
        ("grey velvet sofa under 200 cm wide", ["sofa"], {"colour": "Grey", "material": "Velvet", "width_cm": "<=200"}, None, None),
        ("remove the colour", ["sofa"], {"material": "Velvet", "width_cm": "<=200"}, None, None),
        ("narrowest first", ["sofa"], {"material": "Velvet", "width_cm": "<=200"}, None, "width_low"),
    )),
    ("tables", (
        ("desk under 120 cm wide", ["desk"], {"width_cm": "<=120"}, None, None),
        ("made of wood", ["desk"], {"width_cm": "<=120", "material": "Wood|Engineered wood"}, None, None),
        ("sort by lowest price", ["desk"], {"width_cm": "<=120", "material": "Wood|Engineered wood"}, None, "price_low"),
    )),
    ("lighting", (
        ("dimmable light bulbs", ["light-bulb"], {"dimmable": "yes"}, None, None),
        ("what does lumens mean?", ["light-bulb"], {"dimmable": "yes"}, None, None),
        ("at least 800 lumens", ["light-bulb"], {"dimmable": "yes", "lumens": ">=800"}, None, None),
    )),
    ("rugs", (
        ("blue wool rug", ["rug"], {"colour": "Blue|Navy", "material": "Wool"}, None, None),
        ("any colour", ["rug"], {"material": "Wool"}, None, None),
    )),
)  # fmt: skip


def percent(part: int, whole: int) -> float | None:
    return round(100 * part / whole, 2) if whole else None


def keyword_queries(db: Session, per_category: int) -> list[dict]:
    tagged: dict[str, set[int]] = defaultdict(set)
    shelf = {}
    rows = db.execute(
        select(Product.id, Product.category, ProductSourceRecord.record["item_keywords"])
        .join(ProductSourceRecord, ProductSourceRecord.product_id == Product.id)
        .where(Product.is_active)
    )
    for product, category, keywords in rows:
        shelf[product] = category
        for item in keywords or []:
            text = " ".join(str(item.get("value", "")).lower().split())
            english = str(item.get("language_tag", "")).startswith("en")
            if english and 2 <= len(text.split()) <= 5 and QUERY.fullmatch(text):
                tagged[text].add(product)
    found: dict[str, list[dict]] = defaultdict(list)
    seen: set[frozenset[int]] = set()
    for text, products in sorted(tagged.items()):
        if not 3 <= len(products) <= 60 or frozenset(products) in seen:
            continue
        category, count = Counter(shelf[p] for p in products).most_common(1)[0]
        if count / len(products) >= 0.8:
            seen.add(frozenset(products))
            found[category].append({"text": text, "relevant": products, "category": category})
    pick = random.Random(SEED)  # noqa: S311
    return [
        query
        for category in sorted(found)
        for query in pick.sample(found[category], min(per_category, len(found[category])))
    ]


def relevance(db: Session, settings: Settings, per_category: int) -> dict:
    index, provider = get_index(db), get_embedding_provider(settings)
    if provider is None:
        raise SystemExit("The embedding model is switched off.")
    everything = list(index.facts)
    queries = keyword_queries(db, per_category)
    scores: dict[tuple[str, str], dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    latency = []
    for query in queries:
        text = query["text"]
        words = [i for i, _ in index.bm25.search(text, DEPTH)]
        meaning = [i for i, _ in dense_search(db, provider, text, everything, DEPTH)]
        fused = reciprocal_rank_fusion(words, meaning)
        start = time.perf_counter()
        # Everything a shopper's request goes through: reading it, requirements, search, ranking.
        reply_state = respond_state(db, settings, text)
        shop = [r.product.id for r in choose(db, settings, reply_state).ranked[:DEPTH]]
        latency.append((time.perf_counter() - start) * 1000)
        ranked = {
            "keywords": words,
            "meaning": meaning,
            "hybrid": [c.key for c in fused],
            "hybrid_reranked": [
                c.key for c in rerank_with_features(text, fused, index.title_words.__getitem__)
            ],
            "shop": shop,
        }
        for name, order in ranked.items():
            top = order[:10]
            values = {
                "recall@10": recall_at(order, query["relevant"], 10),
                "mrr@10": reciprocal_rank_at(order, query["relevant"], 10),
                "ndcg@10": ndcg_at(order, dict.fromkeys(query["relevant"], 1.0), 10),
                "right_category@10": sum(index.facts[i].category == query["category"] for i in top)
                / 10,
            }
            for metric, value in values.items():
                scores["all", name][metric].append(value)
                scores[query["category"], name][metric].append(value)

    def table(category: str) -> dict:
        return {
            name: {m: round(statistics.mean(scores[category, name][m]), 3) for m in METRICS}
            for name in SYSTEMS
        }

    counts = Counter(q["category"] for q in queries)
    return {
        "queries": len(queries),
        "products_searched": len(everything),
        "median_answers_per_query": statistics.median(len(q["relevant"]) for q in queries),
        "all": table("all"),
        "ndcg@10_95_percent_interval": {
            name: bootstrap_interval(scores["all", name]["ndcg@10"]) for name in SYSTEMS
        },
        "by_category": {c: {"queries": n, **table(c)} for c, n in sorted(counts.items())},
        "shop_latency_ms": {
            "median": round(statistics.median(latency), 1),
            "p95": round(sorted(latency)[int(0.95 * (len(latency) - 1))], 1),
        },
    }


def respond_state(db: Session, settings: Settings, text: str) -> ShoppingState:
    """What the rules make of a request, as the search page does it."""

    return apply(interpret(text, get_index(db).vocabulary, ()), None)


def requirements(db: Session, settings: Settings, products: list[Product], rounds: int) -> dict:
    """Random real requirements in every category, checked against the stored products."""
    pick = random.Random(SEED)  # noqa: S311
    shelves = defaultdict(list)
    for product in products:
        shelves[product.category].append(product)
    report = {}
    for category, members in sorted(shelves.items()):
        described = [p for p in members if random_attributes(random.Random(1), p)]  # noqa: S311
        shown = broken = missed = 0
        for _ in range(rounds if described else 0):
            wanted = Constraints(
                categories=[category], attributes=random_attributes(pick, pick.choice(described))
            )
            actual = {
                r.product.id for r in choose(db, settings, ShoppingState(constraints=wanted)).ranked
            }
            expected = {p.id for p in members if meets_attributes(p, wanted)}
            shown += len(actual)
            broken += len(actual - expected)
            missed += len(expected - actual)
        report[category] = {
            "products": len(members),
            "searches": rounds if described else 0,
            "returned": shown,
            "violations": broken,
            "eligible_missed": missed,
        }
    total = {
        k: sum(r[k] for r in report.values())
        for k in ("searches", "returned", "violations", "eligible_missed")
    }
    total["violation_rate_percent"] = percent(total["violations"], total["returned"])
    return {"all": total, "by_category": report}


def orders(db: Session, settings: Settings, categories: list[str]) -> dict:
    """Every sort order in every category: values in order, and unlisted ones last."""
    checked = right = 0
    wrong = []
    for category in categories:
        for name, (keys, descending) in SORT_FIELDS.items():
            state = ShoppingState(constraints=Constraints(categories=[category]), sort_by=name)
            ranked = choose(db, settings, state).ranked
            # A category uses one of the possible facts, the one its products list.
            fact = max(
                keys, key=lambda k: sum(BY_KEY[k].value(r.product) is not None for r in ranked)
            )
            values = [BY_KEY[fact].value(r.product) for r in ranked]
            listed = [float(v) for v in values if v is not None]
            good = listed == sorted(listed, reverse=descending) and values[len(listed) :] == [
                None
            ] * (len(values) - len(listed))
            checked += 1
            right += good
            if not good:
                wrong.append(f"{category}: {name}")
    return {"orders_checked": checked, "right": right, "wrong": wrong}


def conversations(db: Session, settings: Settings) -> dict:
    turns = right = 0
    wrong = []
    for name, steps in CONVERSATIONS:
        state = ShoppingState()
        for message, kinds, attributes, price, order in steps:
            state = respond(db, settings, message, state).state
            got = state.constraints
            good = (
                got.kinds == kinds
                and got.attributes == attributes
                and got.max_price == price
                and (order is None or state.sort_by == order)
            )
            turns += 1
            right += good
            if not good:
                wrong.append(f"{name}: {message} -> {got.active()} {state.sort_by}")
    return {
        "conversations": len(CONVERSATIONS),
        "turns": turns,
        "state_right": right,
        "wrong": wrong,
    }


def corrupted(claim: Claim, other: str) -> Iterator[tuple[str, Claim]]:
    """The same claim, wrong in one way."""
    text, ids = claim.text, claim.evidence_ids
    yield "citation removed", Claim(text, ())
    yield "praise added", Claim(text.rstrip(".") + ", with excellent quality.", ids)
    yield "other product named", Claim(f"{other} is a closer match. {text}", ids)
    numbers = list(re.finditer(r"\d[\d,]*(?:\.\d+)?", text))
    if numbers:
        last = numbers[-1]
        changed = f"{float(last.group().replace(',', '')) + 7777:g}"
        yield "number changed", Claim(text[: last.start()] + changed + text[last.end() :], ids)


def answers(db: Session, settings: Settings, products: list[Product], per_category: int) -> dict:
    """Ask about one listed and one unlisted fact of sampled products, as a shopper on their pages."""
    pick = random.Random(SEED)  # noqa: S311
    names = get_index(db).names
    shelves = defaultdict(list)
    for product in products:
        shelves[product.category].append(product)
    report: dict[str, Counter] = {}
    caught: dict[str, Counter] = defaultdict(Counter)
    for category, members in sorted(shelves.items()):
        tally = report[category] = Counter()
        for product in pick.sample(members, min(per_category, len(members))):
            state = ShoppingState(last_results=[product.external_product_id])
            usable = [
                f
                for f in BY_KEY.values()
                if f.attribute and f.filter in ("flag", "min", "max") and _used(f.key, category)
            ]
            listed = [f for f in usable if f.value(product) is not None]
            unlisted = [f for f in usable if f.value(product) is None]
            for group, kind in ((listed, "listed"), (unlisted, "unlisted")):
                if not group:
                    continue
                field = pick.choice(group)
                question = f"what is the {field.label.lower()} of the first one?"
                reply = respond(db, settings, question, state)
                tally[f"{kind}_questions"] += 1
                used = {i for c in reply.answer.claims for i in c.evidence_ids}
                cited = [e for e in reply.evidence.items if e.id in used]
                right = [
                    e
                    for e in cited
                    if (e.product_id, e.field) == (product.external_product_id, field.key)
                ]
                if kind == "listed":
                    tally["answered_with_the_stored_value"] += bool(right) and (
                        field.display(product) in reply.answer.text
                    )
                else:
                    text = reply.answer.text
                    tally["absence_admitted"] += "not list" in text or "does not mention" in text
                    tally["listing_quoted_instead"] += "The listing says:" in text
                for claim in reply.answer.claims:
                    tally["claims"] += 1
                    tally["claims_cited"] += bool(claim.evidence_ids) and set(
                        claim.evidence_ids
                    ) <= {e.id for e in reply.evidence.items}
                    tally["claims_right_product"] += all(
                        e.product_id in (None, product.external_product_id)
                        for e in cited
                        if e.id in claim.evidence_ids
                    )
                    numbers = constraint_numbers(reply.state)
                    for name, bad in corrupted(claim, pick.choice(products).title):
                        caught[name]["tried"] += 1
                        caught[name]["caught"] += bool(problems(bad, cited, numbers, names))
    total: Counter = sum(report.values(), Counter())
    return {
        "composer": settings.generation_model or "rules (no language model)",
        "all": dict(total),
        "citation_coverage_percent": percent(total["claims_cited"], total["claims"]),
        "citation_right_product_percent": percent(total["claims_right_product"], total["claims"]),
        "listed_values_answered_percent": percent(
            total["answered_with_the_stored_value"], total["listed_questions"]
        ),
        "absence_admitted_percent": percent(total["absence_admitted"], total["unlisted_questions"]),
        "unlisted_answered_by_quoting_the_listing_percent": percent(
            total["listing_quoted_instead"], total["unlisted_questions"]
        ),
        "corrupted_claims_caught": {
            k: f"{v['caught']} of {v['tried']}" for k, v in sorted(caught.items())
        },
        "by_category": {c: dict(t) for c, t in report.items()},
    }


def _used(key: str, category: str) -> bool:
    return key in BY_CATEGORY[category].attributes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", type=int, default=20, help="search queries per category")
    parser.add_argument("--rounds", type=int, default=40, help="requirement searches per category")
    parser.add_argument(
        "--products", type=int, default=15, help="products asked about per category"
    )
    parser.add_argument("--out", type=Path, default=Path("../docs/evaluation/catalogue.json"))
    args = parser.parse_args()
    settings = get_settings()
    with session_factory()() as db:
        products = list(
            db.scalars(
                select(Product)
                .where(Product.is_active, Product.source != DEMO_SOURCE)
                .order_by(Product.external_product_id)
            ).unique()
        )
        if not products:
            raise SystemExit("Import a catalogue first.")
        report = {
            "products": len(products),
            "categories": len({p.category for p in products}),
            "relevance": relevance(db, settings, args.queries),
            "requirements": requirements(db, settings, products, args.rounds),
            "sorting": orders(db, settings, sorted({p.category for p in products})),
            "conversations": conversations(db, settings),
            "answers": answers(db, settings, products, args.products),
        }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    brief = {k: v for k, v in report["relevance"].items() if k != "by_category"}
    print(json.dumps({**report, "relevance": brief}, indent=1))


if __name__ == "__main__":
    main()
