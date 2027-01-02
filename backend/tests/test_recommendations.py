"""Hard requirements are checked here by an independent reading of each product, not by the SQL."""

import random
import sys
from pathlib import Path

import pytest
from sqlalchemy import select

from app.evaluation.constraints import meets, random_constraints
from app.models import Product
from app.repositories.products import filter_products
from app.schemas.state import Constraints, ShoppingState
from app.services.ranking.preferences import percentile_ranks, preference_scores
from app.services.recommendations.engine import rank, search

LEGACY = Path(__file__).resolve().parents[2] / "legacy" / "streamlit_prototype"


def test_no_hard_constraint_violations_in_500_random_searches(db, settings):
    pick = random.Random(11)
    everything = list(db.scalars(select(Product).where(Product.is_active)).unique())
    shown = 0
    for number in range(500):
        constraints = random_constraints(pick, ["Cedar", "maple"])
        expected = {p.id for p in everything if meets(p, constraints)}
        eligible, _, _ = filter_products(db, constraints)
        assert {p.id for p in eligible} == expected, constraints
        if number % 10 == 0:
            state = ShoppingState(
                constraints=constraints,
                preferences=["battery"],
                search_text=pick.choice(["", "gaming", "night photography"]),
            )
            _, selection = search(db, settings, state, page_size=48)
            assert {r.product.id for r in selection.ranked} <= expected
            shown += len(selection.ranked)
    assert shown > 0


@pytest.mark.parametrize("wanted", [True, False])
def test_unknown_never_passes_yes_or_no(db, wanted):
    eligible, _, steps = filter_products(db, Constraints(supports_nfc=wanted))
    assert eligible and all(p.spec.supports_nfc is wanted for p in eligible)
    assert steps[0].unknown > 0


def test_ipx8_does_not_satisfy_a_dust_rating(db):
    eligible, _, _ = filter_products(db, Constraints(water_resistance="IP68"))
    assert {p.spec.water_resistance for p in eligible} == {"IP68"}
    eligible, _, _ = filter_products(db, Constraints(water_resistance="IPX8"))
    assert {p.spec.water_resistance for p in eligible} == {"IP68", "IPX8"}


def test_filter_counts_add_up(db):
    eligible, size, steps = filter_products(
        db, Constraints(max_price=30000, supports_5g=True, supports_nfc=True)
    )
    assert steps[0].before == size
    assert all(a.after == b.before for a, b in zip(steps, steps[1:], strict=False))
    assert steps[-1].after == len(eligible)


def test_percentile_ranks_share_ties():
    assert percentile_ranks([10, None, 20, 20]) == [
        pytest.approx(1 / 3),
        None,
        pytest.approx(2.5 / 3),
        pytest.approx(2.5 / 3),
    ]


def test_order_matches_the_prototype_formula(db):
    """Same catalogue, same preferences: the original ranking.py gives the same order and scores.

    Processor tier is compared only for tiers the original could score.
    """
    pd = pytest.importorskip("pandas")
    sys.path.insert(0, str(LEGACY))
    try:
        from src.ranking import rank_products
    finally:
        sys.path.remove(str(LEGACY))
    products = [
        p
        for p in db.scalars(select(Product).order_by(Product.id)).unique()
        if p.spec.processor_tier in ("Entry", "Flagship")
    ]
    frame = pd.DataFrame(
        [
            {
                "id": p.id,
                "Price (INR)": float(p.price),
                "Battery (mAh)": p.spec.battery_mah,
                "Weight (g)": p.spec.weight_g,
                "Display Refresh (Hz)": p.spec.refresh_rate,
                "Processor Tier": p.spec.processor_tier,
            }
            for p in products
        ]
    )
    for preferences in (
        [],
        ["battery"],
        ["lightweight", "display"],
        ["performance", "battery", "display", "lightweight"],
    ):
        old = rank_products(frame, preferences)
        new = rank(products, ShoppingState(preferences=preferences), None)
        # The one intended difference: out-of-stock phones move behind the rest, in the same order.
        gone = {p.id for p in products if p.availability == "out_of_stock"}
        before = old["id"].tolist()
        assert gone and [r.product.id for r in new] == [
            *(i for i in before if i not in gone),
            *(i for i in before if i in gone),
        ]
        scores = dict(zip(before, old["Recommendation Score"], strict=True))
        assert {r.product.id: r.preference for r in new} == pytest.approx(scores, abs=1e-3)


def test_balanced_and_performance_tiers_are_scored(db):
    products = list(db.scalars(select(Product).order_by(Product.id)).unique())
    scores = dict(
        zip(
            [p.spec.processor_tier for p in products],
            preference_scores(products, ["performance"]),
            strict=True,
        )
    )
    assert scores["Entry"] < scores["Balanced"] < scores["Performance"] < scores["Flagship"]


def test_sorting_is_stable_and_puts_unknown_last(db):
    products = list(db.scalars(select(Product).order_by(Product.id)).unique())
    products[3].price = None
    ordered = rank(products, ShoppingState(sort_by="price_low"), None)
    prices = [r.product.price for r in ordered]
    assert prices[-1] is None and prices[:-1] == sorted(prices[:-1])
    again = rank(list(reversed(products)), ShoppingState(sort_by="price_low"), None)
    assert [r.product.id for r in again] == [r.product.id for r in ordered]


def test_ties_break_on_price(db):
    products = list(db.scalars(select(Product).order_by(Product.id)).unique())
    ordered = rank(products, ShoppingState(preferences=["performance"]), None)
    for first, second in zip(ordered, ordered[1:], strict=False):
        if first.score == second.score:
            assert first.product.price <= second.product.price


def test_camera_preference_does_not_rank_by_megapixels(db):
    products = list(db.scalars(select(Product)).unique())
    assert set(preference_scores(products, ["camera"])) == {0.0}
