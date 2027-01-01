"""An independent check of hard requirements, written against the loaded product, not the SQL."""

from __future__ import annotations

import random

from app.models import Product
from app.schemas.state import Constraints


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
