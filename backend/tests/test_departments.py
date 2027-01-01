"""Real records, from data/abo-sample: reading them, and searching several departments."""

import gzip
import json
import random

import pytest
from sqlalchemy import select

from app.models import Product
from app.schemas.state import Constraints, ShoppingState
from app.services.catalogue.fields import BY_KEY
from app.services.catalogue.kinds import kind_of
from app.services.catalogue.names import short_names
from app.services.catalogue.presenter import card
from app.services.catalogue.sources import DEMO_SOURCE
from app.services.ingestion.abo import parse
from app.services.ingestion.abo_attributes import Listing, extract
from app.services.ingestion.abo_taxonomy import exclusion
from app.services.ingestion.pipeline import build_documents, import_records, remove_source
from app.services.rag.assistant import respond
from app.services.rag.validation import problems
from app.services.recommendations.engine import search
from app.services.retrieval.service import get_index
from scripts.import_abo import SAMPLE

SOURCE = "amazon-berkeley-objects"
SIZE = ("width_cm", "depth_cm", "height_cm")


@pytest.fixture(scope="module")
def parsed():
    return parse(SAMPLE / "listings.jsonl.gz", SAMPLE / "images.csv.gz")


@pytest.fixture
def shop(db, parsed):
    """The sample beside the made-up phones, without vectors. Undone after each test."""
    import_records(db, parsed)
    build_documents(db)
    db.flush()
    return db


def talk(db, settings, *messages):
    state, replies = ShoppingState(), []
    for message in messages:
        replies.append(respond(db, settings, message, state))
        state = replies[-1].state
    return replies


# Reading the records


def test_every_record_is_kept_or_counted_as_left_out(parsed):
    outcome = parsed.report["outcome"]
    assert outcome["records"] == sum(n for reason, n in outcome.items() if reason != "records")
    assert len(parsed.rows) == outcome["kept"] > 800
    assert outcome["product_type_not_in_scope"] > 0


def test_originals_are_kept_beside_the_normalised_values(parsed):
    with gzip.open(SAMPLE / "listings.jsonl.gz", "rt") as lines:
        originals = [json.loads(line) for line in lines]
    for row in parsed.rows:
        assert row["record"] in originals
        assert set(row["attributes"]) == set(row["attribute_sources"])
        assert row["source_url"].endswith(row["external_product_id"])
        assert row["image_url"].startswith("https://amazon-berkeley-objects.s3.amazonaws.com/")


def test_prices_and_stock_are_never_made_up(parsed):
    assert all(r["price"] is None and r["availability"] == "unknown" for r in parsed.rows)


@pytest.mark.parametrize(
    ("kind", "title"),
    [
        ("SHOES", "Running shoes"),
        ("SHIRT", "Cotton shirt"),
        ("GROCERY", "Oat biscuits"),
        ("FINERING", "Gold ring"),
    ],
)
def test_clothing_jewellery_and_food_stay_out(kind, title):
    assert exclusion(kind, title, "")


def read(title, *lines, wanted=(), **fields):
    return extract(Listing(title, list(lines), fields), wanted)[0]


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        (
            read("Writing Desk", 'Dimensions: 48"W x 24"D x 30"H', wanted=SIZE),
            {"width_cm": 121.9, "depth_cm": 61, "height_cm": 76.2},
        ),
        (
            read("Electric Kettle, 1.7 L, 2200W", wanted=("capacity_l", "power_w")),
            {"capacity_l": 1.7, "power_w": 2200},
        ),
        (read("Wired Headphones", wanted=("wireless",)), {"wireless": False}),
        (read("In-ear Headphones", wanted=("wireless", "bluetooth", "noise_cancelling")), {}),
        (read("Side Table, Black", color="Black", wanted=("colour",)), {"colour": "Black"}),
        (read("Folding Desk, Pastel Turquoise", color="Black", wanted=("colour",)), {}),
        (read("Modern Wood Desk", color="White", wanted=("colour",)), {"colour": "White"}),
        (
            read("Faux Leather Chair", material="Faux Leather", wanted=("material",)),
            {"material": "Faux leather"},
        ),
    ],
)
def test_values_come_from_the_words_and_silence_stays_unknown(values, expected):
    assert values == expected


@pytest.mark.parametrize(
    ("category", "title", "kind"),
    [
        ("tables", "Mid-Century Wood Writing Desk", "desk"),
        ("tables", "Under-desk pedestal for desks", None),
        ("luggage", "(Renewed) Packing Cubes/Travel Pouch - Large", None),
        ("luggage", "Hardside Spinner Suitcase, 24-Inch", "suitcase"),
        ("speakers", "Banana Plugs for Speaker Wire", None),
    ],
)
def test_a_kind_is_the_thing_itself_not_its_accessory(category, title, kind):
    assert kind_of(category, title, "") == kind


def test_short_names_never_make_two_products_look_the_same():
    long = [
        "Brand Leila Tufted Leather Armchair, 38 in, Cognac",
        "Brand Leila Tufted Leather Armchair, 38 in, Black",
    ]
    assert short_names(long) == {t: t for t in long}
    assert short_names(long[:1])[long[0]] == "Brand Leila Tufted Leather Armchair"


def test_importing_twice_changes_nothing_and_removal_leaves_the_rest(shop, parsed):
    again = import_records(shop, parsed)
    assert (again["created"], again["updated"], again["deactivated"]) == (0, 0, 0)
    phones = len(shop.scalars(select(Product.id).where(Product.source == DEMO_SOURCE)).all())
    assert remove_source(shop, SOURCE) == len(parsed.rows)
    assert len(shop.scalars(select(Product.id)).all()) == phones


# Searching them


def passes(product: Product, c: Constraints) -> bool:
    values = product.attributes or {}
    if c.categories and product.category not in c.categories:
        return False
    if c.kinds and product.kind not in c.kinds:
        return False
    for key, rule in c.attributes.items():
        value = values.get(key)
        if value is None:
            return False
        if rule[:2] in (">=", "<="):
            limit = float(rule[2:])
            if not (value >= limit if rule[0] == ">" else value <= limit):
                return False
        elif rule in ("yes", "no"):
            if value is not (rule == "yes"):
                return False
        elif str(value) not in rule.split("|"):
            return False
    return c.max_price is None or (product.price is not None and product.price <= c.max_price)


def test_no_requirement_is_broken_in_300_random_searches(shop, settings, parsed):
    chance = random.Random(7)
    found = 0
    for _ in range(300):
        row = chance.choice([r for r in parsed.rows if r["attributes"]])
        rules = {}
        for key, value in chance.sample(
            sorted(row["attributes"].items()), k=min(2, len(row["attributes"]))
        ):
            if not BY_KEY[key].filter:
                continue
            if isinstance(value, bool):
                rules[key] = "yes" if value else "no"
            elif isinstance(value, int | float):
                rules[key] = f"{chance.choice(['<=', '>='])}{value}"
            elif key in ("colour", "material", "fit"):
                rules[key] = value
        wanted = Constraints(categories=[row["category"]], attributes=rules)
        result, _ = search(shop, settings, ShoppingState(constraints=wanted), 1, 48)
        for item in result.items:
            product = shop.scalar(
                select(Product).where(Product.external_product_id == item.product.id)
            )
            assert passes(product, wanted), (item.product.title, rules)
            found += 1
    assert found > 1000


@pytest.mark.parametrize(
    ("message", "kinds", "attributes"),
    [
        ("Show me Bluetooth speakers", ["speaker"], {"bluetooth": "yes"}),
        ("Find a coffee machine for a small kitchen", ["coffee-maker"], {}),
        ("desk under 120 cm wide", ["desk"], {"width_cm": "<=120"}),
        ("1.7 litre kettle", ["kettle"], {"capacity_l": ">=1.7"}),
        ("headphones with noise cancelling", ["headphones"], {"noise_cancelling": "yes"}),
        ("dimmable light bulbs", ["light-bulb"], {"dimmable": "yes"}),
    ],
)
def test_requests_become_the_departments_own_requirements(
    shop, settings, message, kinds, attributes
):
    state = talk(shop, settings, message)[-1].state
    assert state.constraints.kinds == kinds
    assert state.constraints.attributes == attributes


def test_a_budget_cannot_be_met_by_products_with_no_price(shop, settings):
    reply = talk(shop, settings, "Find headphones under ₹8,000")[-1]
    assert reply.products == []
    assert reply.state.constraints.max_price == 8000
    assert "can't check your budget" in reply.lead + reply.answer.text


def test_follow_ups_keep_what_still_applies(shop, settings):
    replies = talk(
        shop,
        settings,
        "Show me headphones",
        "Only show products with Bluetooth.",
        "lightest first",
        "show me desks instead",
    )
    second, third, last = (r.state for r in replies[1:])
    assert second.constraints.attributes == third.constraints.attributes == {"bluetooth": "yes"}
    assert third.sort_by == "weight_low"
    weights = [
        p.attributes["weight_kg"] for p in replies[2].products if "weight_kg" in p.attributes
    ]
    assert weights == sorted(weights)
    assert last.constraints.kinds == ["desk"]
    assert last.constraints.attributes == {}


def test_answers_cite_the_listing_and_admit_what_it_does_not_say(shop, settings):
    names = get_index(shop).names
    questions = (
        "bluetooth speakers",
        "compare the first two",
        "does it have a warranty?",
        "something similar",
    )
    for reply in talk(shop, settings, *questions):
        for claim in reply.answer.claims:
            assert (
                problems(
                    claim,
                    reply.evidence.items,
                    all_titles=names,
                    allowed_numbers=range(10_000),
                )
                == []
            )
    answer = talk(
        shop,
        settings,
        "bluetooth speakers",
        "does the first one play vinyl records?",
    )[-1]
    assert "does not mention" in answer.answer.text


def test_a_card_leads_with_what_was_asked(shop):
    product = shop.scalar(
        select(Product)
        .where(Product.kind == "headphones", Product.attributes.has_key("weight_kg"))
        .limit(1)
    )
    assert card(product, ("weight_kg",)).highlights[0].key == "weight_kg"
