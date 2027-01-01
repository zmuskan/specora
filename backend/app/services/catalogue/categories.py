"""Shopping shortcuts. Each is a set of requirements, and its count comes from the catalogue."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.repositories.products import filter_products
from app.schemas.api import Category
from app.schemas.state import Constraints

CATEGORIES = (
    ("under-15000", "Under ₹15,000", "Lower-priced phones", {"max_price": 15000}),
    ("under-25000", "Under ₹25,000", "Mid-priced and below", {"max_price": 25000}),
    ("5g", "5G phones", "Listed with 5G support", {"supports_5g": True}),
    ("big-battery", "6000 mAh and up", "Largest listed batteries", {"min_battery_mah": 6000}),
    ("storage", "256 GB and up", "Room for photos and apps", {"min_storage_gb": 256}),
    ("light", "180 g or lighter", "Easier to hold", {"max_weight_g": 180}),
    ("water", "IP67 and up", "Rated against water", {"water_resistance": "IP67"}),
    ("nfc", "With NFC", "Listed with NFC support", {"supports_nfc": True}),
)


def list_categories(db: Session) -> list[Category]:
    found = []
    for key, title, description, constraints in CATEGORIES:
        products, _, _ = filter_products(db, Constraints(**constraints))
        if products:
            found.append(
                Category(
                    key=key,
                    title=title,
                    description=description,
                    count=len(products),
                    constraints=constraints,
                )
            )
    return found
