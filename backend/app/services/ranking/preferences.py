"""Preference scoring, ported from the prototype's ranking.py.

Camera is never scored from megapixels, because megapixels do not establish image quality.
Battery capacity is a stand-in for battery preference, not a measure of running time.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.models import Product
from app.services.catalogue.fields import BY_KEY, Facts

PREFERENCES = ("battery", "camera", "performance", "display", "lightweight", "compact")

WEIGHTS = {"battery": 3.0, "performance": 2.0, "display": 1.0, "lightweight": 2.0, "compact": 2.0}
POSITION_MULTIPLIERS = (3.0, 2.0, 1.0)
LATER_MULTIPLIER = 0.75

# "balanced" and "performance" are tiers the real catalogue uses (visible in the prototype's
# screenshots) that the prototype did not score. A tier missing here is left unscored, and the
# import report lists it.
PROCESSOR_SCORES = {
    "entry": 1,
    "basic": 1,
    "mid": 2,
    "mid-range": 2,
    "balanced": 2,
    "high": 3,
    "high-end": 3,
    "performance": 3,
    "flagship": 4,
}


def percentile_ranks(values: Sequence[float | None]) -> list[float | None]:
    """Same result as pandas rank(pct=True): ties share their average rank, None stays None."""
    known = sorted(v for v in values if v is not None)
    if not known:
        return [None] * len(values)
    positions: dict[float, list[int]] = {}
    for position, value in enumerate(known, start=1):
        positions.setdefault(value, []).append(position)
    average = {v: sum(p) / len(p) / len(known) for v, p in positions.items()}
    return [None if v is None else average[v] for v in values]


# The same wish is measured by a different fact in each category. The first one that any product
# here lists is used, so hours are never ranked against milliampere-hours.
BATTERY = ("battery_mah", "battery_hours", "battery_capacity_mah")
WEIGHT = ("weight_g", "weight_kg")
COMPACT = ("width_cm", "depth_cm", "height_cm", "capacity_l")


def _first_listed(products: Sequence[Product | Facts], keys: Sequence[str]) -> list[float | None]:
    for key in keys:
        values = [BY_KEY[key].value(p) for p in products]
        if any(v is not None for v in values):
            return values
    return [None] * len(products)


def _signal(products: Sequence[Product | Facts], preference: str) -> list[float | None]:
    if preference == "battery":
        return percentile_ranks(_first_listed(products, BATTERY))
    if preference == "display":
        return percentile_ranks(_first_listed(products, ("refresh_rate",)))
    if preference == "lightweight":
        ranks = percentile_ranks(_first_listed(products, WEIGHT))
        return [None if r is None else 1 - r for r in ranks]
    if preference == "compact":
        # The average place across whichever sizes are listed. None listed means no score.
        columns = [percentile_ranks([BY_KEY[k].value(p) for p in products]) for k in COMPACT]
        known = [[r for r in row if r is not None] for row in zip(*columns, strict=True)]
        return [1 - sum(row) / len(row) if row else None for row in known]
    if preference == "performance":
        tiers = [BY_KEY["processor_tier"].value(p) for p in products]
        scores = [PROCESSOR_SCORES.get((t or "").lower()) for t in tiers]
        return [None if s is None else s / 4 for s in scores]
    return [None] * len(products)  # camera: no fair signal in the catalogue


def preference_scores(
    products: Sequence[Product | Facts], preferences: Sequence[str]
) -> list[float]:
    """Order matters: the first preference counts three times as much as the third."""
    totals = [0.0] * len(products)
    for position, preference in enumerate(dict.fromkeys(preferences)):
        if preference not in WEIGHTS:
            continue
        multiplier = (
            POSITION_MULTIPLIERS[position]
            if position < len(POSITION_MULTIPLIERS)
            else LATER_MULTIPLIER
        )
        for index, signal in enumerate(_signal(products, preference)):
            if signal is not None:
                totals[index] += signal * WEIGHTS[preference] * multiplier
    return [round(t, 4) for t in totals]
