"""Where one product stands among others of its kind, as counts of listed values.

These are measurements and not judgements: "lighter than 20 of 30" and never "better".
"""

from __future__ import annotations

from collections.abc import Iterable

from app.models import Product
from app.services.catalogue.fields import BY_KEY, Facts
from app.services.catalogue.kinds import BY_KIND
from app.services.catalogue.taxonomy import BY_CATEGORY

# fact, whether lower is usually wanted, wording when ahead, wording when behind
PHONE_MEASURES = (
    ("price", True, "Costs less than", "Costs more than"),
    ("battery_mah", False, "Larger battery than", "Smaller battery than"),
    ("refresh_rate", False, "Higher refresh rate than", "Lower refresh rate than"),
    ("ram_gb", False, "More RAM than", "Less RAM than"),
    ("storage_gb", False, "More storage than", "Less storage than"),
    ("weight_g", True, "Lighter than", "Heavier than"),
)
MEASURES = (
    ("price", True, "Costs less than", "Costs more than"),
    ("battery_hours", False, "Longer stated battery time than", "Shorter stated battery time than"),
    ("battery_capacity_mah", False, "Larger battery than", "Smaller battery than"),
    ("capacity_l", False, "Holds more than", "Holds less than"),
    ("power_w", False, "Higher listed power than", "Lower listed power than"),
    ("lumens", False, "Brighter listed output than", "Dimmer listed output than"),
    ("max_load_kg", False, "Higher listed load than", "Lower listed load than"),
    ("cable_length_m", False, "Longer than", "Shorter than"),
    ("width_cm", True, "Narrower than", "Wider than"),
    ("weight_kg", True, "Lighter than", "Heavier than"),
)
NOTABLE = 0.6  # mention a measure only if it beats, or trails, at least this share
MIN_OTHERS = 5  # too few products make a comparison meaningless
PHONE_CHECKS = ("supports_5g", "supports_nfc", "water_resistance")
MAX_LINES = 4


def standing(facts: Iterable[Facts], product: Product) -> tuple[list[str], list[str]]:
    phone = product.category == "phones"
    others = [
        p
        for p in facts
        if p.id != product.id and p.category == product.category and p.kind == product.kind
    ]
    kind = BY_KIND.get(product.kind or "")
    plural = kind.plural if kind else BY_CATEGORY[product.category].plural
    strengths: list[str] = []
    considerations: list[str] = []
    for key, lower_wanted, ahead, behind in PHONE_MEASURES if phone else MEASURES:
        field = BY_KEY[key]
        mine = field.value(product)
        values = [v for p in others if (v := field.value(p)) is not None]
        if mine is None or len(values) < MIN_OTHERS:
            continue
        below = sum(float(v) < float(mine) for v in values)
        above = sum(float(v) > float(mine) for v in values)
        beaten, beaten_by = (above, below) if lower_wanted else (below, above)
        which = "here" if phone else "that list it"
        if beaten >= NOTABLE * len(values):
            strengths.append(f"{ahead} {beaten} of {len(values)} other {plural} {which}")
        elif beaten_by >= NOTABLE * len(values):
            considerations.append(f"{behind} {beaten_by} of {len(values)} other {plural} {which}")
    checks = PHONE_CHECKS if phone else BY_CATEGORY[product.category].attributes[:4]
    missing = [BY_KEY[k].label for k in checks if BY_KEY[k].value(product) is None]
    strengths, considerations = strengths[:MAX_LINES], considerations[:MAX_LINES]
    if missing:
        considerations.append(f"Not listed: {', '.join(missing)}")
    return strengths, considerations
