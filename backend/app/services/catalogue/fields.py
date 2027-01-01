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
from app.services.catalogue.taxonomy import BY_CATEGORY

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


def format_mass(kilograms: float | int) -> str:
    grams = float(kilograms) * 1000
    return f"{format_number(round(grams))} g" if grams < 1000 else f"{format_number(kilograms)} kg"


@dataclass(frozen=True, slots=True)
class Facts:
    """One product's listed values, held in memory so thousands can be ranked at once.

    It has the same names as the Product row, so every Field reads either one.
    """

    id: int
    external_product_id: str
    title: str
    brand: str
    category: str
    kind: str | None
    price: Any
    availability: str
    attributes: dict[str, Any]
    family: str | None
    image_url: str | None
    pictures: int
    spec: Any = None


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    kind: str  # money, number, mass, bool, text
    unit: str = ""
    on_product: bool = False
    # Kept in products.attributes. Which categories use it is set in taxonomy.py.
    attribute: bool = False
    filter: str = ""  # flag, min, max, options or fits: how shoppers can require it

    def value(self, product: Product | Facts) -> Any:
        if self.attribute:
            return (product.attributes or {}).get(self.key)
        if not self.on_product and product.spec is None:
            return None
        raw = getattr(product if self.on_product else product.spec, self.key)
        if self.key == "availability":
            return None if raw == "unknown" else raw
        return float(raw) if self.kind in ("money", "number") and raw is not None else raw

    def display(self, product: Product | Facts) -> str:
        value = self.value(product)
        if value is None or value == "":
            return NOT_LISTED
        if self.key == "availability":
            return "In stock" if value == "in_stock" else "Out of stock"
        formatters: dict[str, Callable[[Any], str]] = {
            "money": format_inr,
            "number": lambda v: f"{format_number(v)}{self.unit}",
            "mass": format_mass,
            "bool": lambda v: "Yes" if v else "No",
            "text": str,
        }
        return formatters[self.kind](value)


PHONE_FIELDS: tuple[Field, ...] = (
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


def _attribute(key: str, label: str, kind: str, unit: str = "", filter: str = "") -> Field:
    return Field(key, label, kind, unit, attribute=True, filter=filter)


ATTRIBUTE_FIELDS: tuple[Field, ...] = (
    _attribute("wireless", "Wireless", "bool", filter="flag"),
    _attribute("bluetooth", "Bluetooth", "bool", filter="flag"),
    _attribute("bluetooth_version", "Bluetooth version", "number", filter="min"),
    _attribute("noise_cancelling", "Noise cancelling", "bool", filter="flag"),
    _attribute("battery_hours", "Stated battery time", "number", " hours", "min"),
    _attribute("microphone", "Microphone", "bool", filter="flag"),
    _attribute("fit", "Fit", "text", filter="options"),
    _attribute("water_resistant", "Water resistant", "bool", filter="flag"),
    _attribute("power_w", "Power", "number", " W", "min"),
    _attribute("capacity_l", "Capacity", "number", " L", "min"),
    _attribute("usb_c", "USB-C", "bool", filter="flag"),
    _attribute("resolution", "Supported resolution", "text", filter="options"),
    _attribute("screen_size_in", "Screen size", "number", " inches", "min"),
    _attribute("cable_length_m", "Cable length", "number", " m", "min"),
    _attribute("battery_capacity_mah", "Battery capacity", "number", " mAh", "min"),
    _attribute("rechargeable", "Rechargeable", "bool", filter="flag"),
    _attribute("wifi", "Wi-Fi", "bool", filter="flag"),
    _attribute("voice_assistant", "Works with", "text", filter="options"),
    _attribute("lumens", "Brightness", "number", " lumens", "min"),
    _attribute("colour_temperature_k", "Colour temperature", "number", " K"),
    _attribute("dimmable", "Dimmable", "bool", filter="flag"),
    _attribute("bulb_included", "Bulb included", "bool", filter="flag"),
    _attribute("bed_size", "Bed size", "text", filter="options"),
    _attribute("thread_count", "Thread count", "number", filter="min"),
    _attribute("dishwasher_safe", "Dishwasher safe", "bool", filter="flag"),
    _attribute("induction", "Works on induction", "bool", filter="flag"),
    _attribute("max_load_kg", "Maximum load", "mass", filter="min"),
    _attribute("width_cm", "Width", "number", " cm", "max"),
    _attribute("depth_cm", "Depth or length", "number", " cm", "max"),
    _attribute("height_cm", "Height", "number", " cm", "max"),
    _attribute("weight_kg", "Weight", "mass", filter="max"),
    _attribute("material", "Material", "text", filter="options"),
    _attribute("colour", "Colour", "text", filter="options"),
    _attribute("finish", "Finish", "text"),
    _attribute("case_type", "Type", "text", filter="options"),
    _attribute("paper_size", "Paper size", "text", filter="options"),
    _attribute("piece_count", "Pieces", "number", filter="min"),
    _attribute("pack_count", "Pack size", "number", filter="min"),
    _attribute("condition", "Condition", "text", filter="options"),
    _attribute("compatible_with", "Fits", "text", filter="fits"),
    _attribute("listed_size", "Size on record", "text"),
    _attribute("model_number", "Model number", "text"),
    _attribute("model_year", "Model year", "number"),
)
FIELDS = PHONE_FIELDS + ATTRIBUTE_FIELDS
BY_KEY = {field.key: field for field in FIELDS}
ATTRIBUTES = {field.key: field for field in ATTRIBUTE_FIELDS}


def fields_for(product: Product | Facts) -> tuple[Field, ...]:
    """Every field that makes sense for this product, the most useful first."""
    if product.category == "phones":
        return PHONE_FIELDS
    first = BY_CATEGORY[product.category].attributes if product.category in BY_CATEGORY else ()
    listed = [k for k in ATTRIBUTES if k in (product.attributes or {}) and k not in first]
    return (BY_KEY["price"], BY_KEY["availability"], *(BY_KEY[k] for k in (*first, *listed)))


def normalize_text(text: str) -> str:
    """Lower-case words and digits. Used for titles, queries and lexical search."""
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))
