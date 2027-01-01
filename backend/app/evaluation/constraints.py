"""An independent check of hard requirements, written against the loaded product, not the SQL."""

from __future__ import annotations

import random

from app.models import Product
from app.schemas.state import Constraints
from app.services.catalogue.fields import BY_KEY


def meets_attributes(product: Product, c: Constraints) -> bool:
    """The shelf, the kind and each category requirement, where a missing value never passes."""
    if c.categories and product.category not in c.categories:
        return False
    if c.kinds and product.kind not in c.kinds:
        return False
    for key, rule in c.attributes.items():
        value = (product.attributes or {}).get(key)
        if value is None:
            return False
        if rule.startswith((">=", "<=")):
            limit = float(rule[2:])
            if value < limit if rule[0] == ">" else value > limit:
                return False
        elif rule in ("yes", "no"):
            if value is not (rule == "yes"):
                return False
        elif str(value) not in rule.split("|"):
            return False
    return True


def random_attributes(pick: random.Random, product: Product) -> dict[str, str]:
    """One to three requirements built from a real product's values, so they are never absurd."""
    usable = [
        (key, value)
        for key, value in sorted((product.attributes or {}).items())
        if BY_KEY[key].filter and BY_KEY[key].filter != "fits"
    ]
    rules = {}
    for key, value in pick.sample(usable, min(len(usable), pick.randint(1, 3))):
        if isinstance(value, bool):
            rules[key] = "yes" if value else "no"
        elif isinstance(value, int | float):
            rules[key] = f"{pick.choice(('>=', '<='))}{value}"
        else:
            rules[key] = value
    return rules


def meets(product: Product, c: Constraints) -> bool:
    spec = product.spec

    def at_least(value, minimum):
        return minimum is None or (value is not None and value >= minimum)

    def flag(value, wanted):
        return wanted is None or (value is not None and value == wanted)

    price = float(product.price) if product.price is not None else None
    rating = c.water_resistance
    water = True
    if rating:
        dust, wet = rating[2], rating[3]
        water = (dust == "X" or at_least(spec.ip_dust, int(dust))) and (
            wet == "X" or at_least(spec.ip_water, int(wet))
        )
    return all(
        (
            c.max_price is None or (price is not None and price <= c.max_price),
            at_least(price, c.min_price),
            at_least(spec.ram_gb, c.min_ram_gb),
            at_least(spec.storage_gb, c.min_storage_gb),
            at_least(spec.battery_mah, c.min_battery_mah),
            at_least(spec.refresh_rate, c.min_refresh_rate),
            at_least(spec.main_camera_mp, c.min_main_camera_mp),
            c.max_weight_g is None
            or (spec.weight_g is not None and spec.weight_g <= c.max_weight_g),
            flag(spec.supports_5g, c.supports_5g),
            flag(spec.supports_nfc, c.supports_nfc),
            flag(spec.wireless_charging, c.wireless_charging),
            flag(spec.dual_sim, c.dual_sim),
            water,
            not c.in_stock or product.availability == "in_stock",
            not c.brands_include or product.brand.lower() in [b.lower() for b in c.brands_include],
            product.brand.lower() not in [b.lower() for b in c.brands_exclude],
        )
    )


def random_constraints(pick: random.Random, brands: list[str]) -> Constraints:
    options = {
        "max_price": [12000, 20000, 30000, 45000],
        "min_price": [10000, 25000],
        "min_ram_gb": [6, 8, 12],
        "min_storage_gb": [128, 256],
        "min_battery_mah": [5000, 6000],
        "min_refresh_rate": [90, 120],
        "min_main_camera_mp": [48, 100],
        "max_weight_g": [170, 200],
        "supports_5g": [True, False],
        "supports_nfc": [True, False],
        "wireless_charging": [True, False],
        "dual_sim": [True],
        "water_resistance": ["IP54", "IP67", "IP68", "IPX8"],
        "in_stock": [True],
        "brands_include": [[b] for b in brands],
        "brands_exclude": [[b] for b in brands],
    }
    names = pick.sample(sorted(options), pick.randint(1, 4))
    return Constraints(**{name: pick.choice(options[name]) for name in names})
