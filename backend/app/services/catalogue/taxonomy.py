"""The shop's categories, and which attributes matter in each one.

A category decides what can be filtered, compared and shown first. An attribute that is not
named for a category is never offered as a filter there, so nobody is asked for a sofa's RAM.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CategoryDef:
    key: str
    label: str
    noun: str  # singular, used in sentences
    plural: str
    group: str
    attributes: tuple[str, ...]  # most useful first
    words: str  # how shoppers ask for it, as one regular expression


SIZE = ("width_cm", "depth_cm", "height_cm", "weight_kg")
LOOK = ("colour", "material")

PHONES = CategoryDef(
    "phones",
    "Phones",
    "phone",
    "phones",
    "Electronics",
    (
        "ram_gb",
        "storage_gb",
        "battery_mah",
        "refresh_rate",
        "supports_5g",
        "supports_nfc",
        "weight_g",
        "water_resistance",
    ),
    r"(?:smart|cell ?|mobile )?phones?|mobiles?|handsets?",
)

CATEGORIES: tuple[CategoryDef, ...] = (
    PHONES,
    CategoryDef(
        "headphones",
        "Headphones",
        "pair of headphones",
        "headphones",
        "Electronics",
        (
            "wireless",
            "noise_cancelling",
            "battery_hours",
            "bluetooth",
            "bluetooth_version",
            "microphone",
            "fit",
            "colour",
            "weight_kg",
        ),
        r"head ?phones and earphones",
    ),
    CategoryDef(
        "speakers",
        "Speakers and audio",
        "speaker",
        "speakers and audio",
        "Electronics",
        (
            "bluetooth",
            "power_w",
            "battery_hours",
            "bluetooth_version",
            "water_resistant",
            "microphone",
            "colour",
            "weight_kg",
        ),
        r"audio(?: equipment| gear)?|hi-?fi|music gear",
    ),
    CategoryDef(
        "computer-accessories",
        "Computer accessories",
        "computer accessory",
        "computer accessories",
        "Electronics",
        (
            "bluetooth",
            "wireless",
            "usb_c",
            "resolution",
            "cable_length_m",
            "screen_size_in",
            "colour",
            "weight_kg",
        ),
        r"(?:computer|pc|laptop) accessor(?:y|ies)|peripherals?",
    ),
    CategoryDef(
        "cables-power",
        "Cables, chargers and batteries",
        "cable or charger",
        "cables, chargers and batteries",
        "Electronics",
        (
            "cable_length_m",
            "usb_c",
            "resolution",
            "battery_capacity_mah",
            "pack_count",
            "power_w",
            "rechargeable",
            "colour",
        ),
        r"power accessories|cables and chargers",
    ),
    CategoryDef(
        "phone-cases",
        "Phone cases and protectors",
        "phone case or protector",
        "phone cases and protectors",
        "Electronics",
        ("colour", "material", "case_type"),
        r"(?:phone|mobile) accessor(?:y|ies)",
    ),
    CategoryDef(
        "cameras",
        "Camera gear",
        "piece of camera gear",
        "camera gear",
        "Electronics",
        ("height_cm", "water_resistant", "colour", "material", "weight_kg"),
        r"camera (?:gear|accessor(?:y|ies)|equipment)|photography(?: gear)?",
    ),
    CategoryDef(
        "tv-mounts",
        "TV mounts and accessories",
        "TV accessory",
        "TV mounts and accessories",
        "Electronics",
        ("screen_size_in", "max_load_kg", "resolution", "colour", "weight_kg"),
        r"tv accessor(?:y|ies)",
    ),
    CategoryDef(
        "smart-home",
        "Home security",
        "home security product",
        "home security products",
        "Electronics",
        ("wifi", "voice_assistant", "colour", "material", "weight_kg"),
        r"(?:home )?security(?: products?)?|locks?",
    ),
    CategoryDef(
        "kitchen-appliances",
        "Kitchen appliances",
        "kitchen appliance",
        "kitchen appliances",
        "Kitchen",
        (
            "capacity_l",
            "power_w",
            "width_cm",
            "depth_cm",
            "height_cm",
            "weight_kg",
            "material",
            "colour",
        ),
        r"(?:small )?kitchen appliances?",
    ),
    CategoryDef(
        "home-appliances",
        "Home appliances",
        "home appliance",
        "home appliances",
        "Home",
        ("power_w", "capacity_l", "width_cm", "height_cm", "weight_kg", "colour"),
        r"(?:home |household )appliances?",
    ),
    CategoryDef(
        "cookware",
        "Cookware and tableware",
        "piece of cookware or tableware",
        "cookware and tableware",
        "Kitchen",
        ("capacity_l", "material", "piece_count", "dishwasher_safe", "induction", "colour"),
        r"cookware|tableware|kitchenware|kitchen (?:tools?|utensils?)|utensils?",
    ),
    CategoryDef(
        "seating",
        "Sofas and chairs",
        "seat",
        "sofas and chairs",
        "Furniture",
        ("width_cm", "depth_cm", "height_cm", "material", "colour", "weight_kg"),
        r"seating|living room furniture",
    ),
    CategoryDef(
        "tables",
        "Tables and desks",
        "table or desk",
        "tables and desks",
        "Furniture",
        ("width_cm", "depth_cm", "height_cm", "material", "colour", "weight_kg"),
        r"tables and desks",
    ),
    CategoryDef(
        "beds",
        "Beds and mattresses",
        "bed",
        "beds and mattresses",
        "Furniture",
        ("bed_size", "width_cm", "height_cm", "material", "colour", "weight_kg"),
        r"bedroom furniture|beds and mattresses",
    ),
    CategoryDef(
        "storage",
        "Storage and organisation",
        "storage product",
        "storage and organisation",
        "Furniture",
        ("width_cm", "depth_cm", "height_cm", "material", "colour", "weight_kg"),
        r"storage(?: and organi[sz]ation)?|organi[sz]ation",
    ),
    CategoryDef(
        "lighting",
        "Lighting",
        "light",
        "lighting",
        "Home",
        (
            "lumens",
            "colour_temperature_k",
            "dimmable",
            "bulb_included",
            "power_w",
            "height_cm",
            "colour",
            "material",
        ),
        r"lighting|lights?",
    ),
    CategoryDef(
        "rugs",
        "Rugs and mats",
        "rug or mat",
        "rugs and mats",
        "Home",
        ("width_cm", "depth_cm", "material", "colour", "weight_kg"),
        r"rugs and mats",
    ),
    CategoryDef(
        "decor",
        "Decor",
        "decor piece",
        "decor",
        "Home",
        ("width_cm", "height_cm", "material", "colour", "weight_kg"),
        r"(?:home |wall )?d[eé]cor(?:ations?)?|ornaments?",
    ),
    CategoryDef(
        "bedding-bath",
        "Bedding, bath and curtains",
        "bedding or bath product",
        "bedding, bath and curtains",
        "Home",
        ("bed_size", "thread_count", "material", "piece_count", "colour", "weight_kg"),
        r"bedding|bath(?:room)? (?:linen|textiles)|home textiles",
    ),
    CategoryDef(
        "home-improvement",
        "Tools and hardware",
        "tool or hardware item",
        "tools and hardware",
        "Home",
        ("material", "finish", "piece_count", "width_cm", "max_load_kg", "weight_kg"),
        r"(?:hand )?tools?|hardware|home improvement|diy",
    ),
    CategoryDef(
        "outdoor",
        "Garden and outdoor",
        "garden or outdoor product",
        "garden and outdoor products",
        "Home",
        ("water_resistant", "material", "width_cm", "height_cm", "colour", "weight_kg"),
        r"garden(?:ing)?|outdoor(?: living| products?)?|camping(?: gear)?|patio",
    ),
    CategoryDef(
        "office",
        "Office and stationery",
        "office product",
        "office and stationery",
        "More",
        ("pack_count", "paper_size", "colour", "material", "width_cm", "weight_kg"),
        r"office supplies|office products?|stationery",
    ),
    CategoryDef(
        "pets",
        "Pet supplies",
        "pet product",
        "pet supplies",
        "More",
        ("width_cm", "height_cm", "material", "colour", "weight_kg"),
        r"pet (?:supplies|products?|stuff)",
    ),
    CategoryDef(
        "fitness",
        "Sports and fitness",
        "sports or fitness product",
        "sports and fitness products",
        "More",
        ("weight_kg", "material", "width_cm", "depth_cm", "colour"),
        r"(?:fitness|sports?)(?: equipment| gear)?|(?:gym|exercise) equipment|home gym",
    ),
    CategoryDef(
        "luggage",
        "Luggage and bags",
        "bag or suitcase",
        "luggage and bags",
        "More",
        ("capacity_l", "height_cm", "width_cm", "depth_cm", "weight_kg", "material", "colour"),
        r"luggage and bags|travel gear|travel bags?|(?<!\w )bags?",
    ),
    CategoryDef(
        "car",
        "Car accessories",
        "car accessory",
        "car accessories",
        "More",
        ("material", "width_cm", "colour", "weight_kg"),
        r"car accessor(?:y|ies)|automotive",
    ),
    CategoryDef(
        "toys-baby",
        "Toys and baby",
        "toy or baby product",
        "toys and baby products",
        "More",
        ("material", "piece_count", "colour", "weight_kg"),
        r"baby products?|toys and games|kids.? toys",
    ),
)
BY_CATEGORY = {c.key: c for c in CATEGORIES}


def plural_for(categories: list[str] | tuple[str, ...] | set[str]) -> tuple[str, str]:
    """Singular and plural nouns for a set of categories. Mixed sets are just products."""
    keys = set(categories)
    if len(keys) == 1 and (one := BY_CATEGORY.get(next(iter(keys)))):
        return one.noun, one.plural
    return "product", "products"
