"""Where one phone stands among the others, as counts of listed values. No judgement of quality."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Product
from app.models import ProductSpecification as Spec
from app.services.catalogue.fields import BY_KEY

# key, column, whether lower is usually wanted, wording when ahead, wording when behind
MEASURES = (
    ("price", Product.price, True, "Costs less than", "Costs more than"),
    ("battery_mah", Spec.battery_mah, False, "Larger battery than", "Smaller battery than"),
    (
        "refresh_rate",
        Spec.refresh_rate,
        False,
        "Higher refresh rate than",
        "Lower refresh rate than",
    ),
    ("ram_gb", Spec.ram_gb, False, "More RAM than", "Less RAM than"),
    ("storage_gb", Spec.storage_gb, False, "More storage than", "Less storage than"),
    ("weight_g", Spec.weight_g, True, "Lighter than", "Heavier than"),
)
NOTABLE = 0.6  # mention a measure only if it beats, or trails, at least this share
MIN_OTHERS = 5  # too few phones make a comparison meaningless
CHECK_IF_MISSING = ("supports_5g", "supports_nfc", "water_resistance")


def standing(db: Session, product: Product) -> tuple[list[str], list[str]]:
    columns = []
    for key, column, *_ in MEASURES:
        value = BY_KEY[key].value(product) or 0  # a missing value is skipped below
        columns += [
            func.count(column),
            func.count().filter(column < value),
            func.count().filter(column > value),
        ]
    row = db.execute(
        select(*columns)
        .select_from(Product)
        .join(Spec)
        .where(Product.is_active, Product.id != product.id)
    ).one()
    strengths: list[str] = []
    considerations: list[str] = []
    for index, (key, _, lower_wanted, ahead, behind) in enumerate(MEASURES):
        others, below, above = row[index * 3 : index * 3 + 3]
        if BY_KEY[key].value(product) is None or others < MIN_OTHERS:
            continue
        beaten, beaten_by = (above, below) if lower_wanted else (below, above)
        if beaten >= NOTABLE * others:
            strengths.append(f"{ahead} {beaten} of {others} other phones here")
        elif beaten_by >= NOTABLE * others:
            considerations.append(f"{behind} {beaten_by} of {others} other phones here")
    missing = [BY_KEY[k].label for k in CHECK_IF_MISSING if BY_KEY[k].value(product) is None]
    if missing:
        considerations.append(f"Not listed: {', '.join(missing)}")
    return strengths, considerations
