"""The one list of product facts: how each is stored, named and shown.

Documents, evidence, comparison and the API all read from here, so a fact is formatted the same
way everywhere and an unknown value is always "Not listed".
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.models import Product

NOT_LISTED = "Not listed"


def format_inr(value: float | int) -> str:
    """Indian digit grouping: 125000 becomes ₹1,25,000."""
    amount = str(int(round(float(value))))
    head, tail = amount[:-3], amount[-3:]
    groups: list[str] = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join([*groups, tail])


def format_number(value: float | int) -> str:
    number = float(value)
    return str(int(number)) if number.is_integer() else f"{number:.1f}"


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    kind: str  # money, number, bool, text
    unit: str = ""
    on_product: bool = False

    def value(self, product: Product) -> Any:
        raw = getattr(product if self.on_product else product.spec, self.key)
        if self.key == "availability":
            return None if raw == "unknown" else raw
        return float(raw) if self.kind in ("money", "number") and raw is not None else raw

    def display(self, product: Product) -> str:
        value = self.value(product)
        if value is None or value == "":
            return NOT_LISTED
        if self.key == "availability":
            return "In stock" if value == "in_stock" else "Out of stock"
        formatters: dict[str, Callable[[Any], str]] = {
            "money": format_inr,
            "number": lambda v: f"{format_number(v)}{self.unit}",
            "bool": lambda v: "Yes" if v else "No",
            "text": str,
        }
        return formatters[self.kind](value)


FIELDS: tuple[Field, ...] = (
    Field("price", "Price", "money", on_product=True),
    Field("availability", "Availability", "text", on_product=True),
    Field("ram_gb", "RAM", "number", " GB"),
    Field("storage_gb", "Storage", "number", " GB"),
    Field("processor", "Processor", "text"),
    Field("processor_tier", "Processor tier", "text"),
    Field("battery_mah", "Battery capacity", "number", " mAh"),
    Field("display_size", "Display size", "number", " inches"),
    Field("refresh_rate", "Refresh rate", "number", " Hz"),
    Field("main_camera_mp", "Main camera resolution", "number", " MP"),
    Field("supports_5g", "5G", "bool"),
    Field("supports_nfc", "NFC", "bool"),
    Field("weight_g", "Weight", "number", " g"),
    Field("water_resistance", "Water resistance", "text"),
    Field("wireless_charging", "Wireless charging", "bool"),
    Field("dual_sim", "Dual SIM", "bool"),
    Field("operating_system", "Operating system", "text"),
    Field("warranty_months", "Warranty", "number", " months"),
    Field("delivery_days", "Delivery estimate", "number", " days"),
)
BY_KEY = {field.key: field for field in FIELDS}


def normalize_text(text: str) -> str:
    """Lower-case words and digits. Used for titles, queries and lexical search."""
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))
