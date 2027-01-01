"""A made-up workbook for automated tests and local UI checks. It is not the shop's catalogue.

Brands are tree names and IDs start with FX, so a fixture can never be mistaken for a real phone.

    python -m tests.fixture_catalogue ../data/test-fixture.xlsx
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

import pandas as pd

BRANDS = ("Alder", "Birch", "Cedar", "Maple", "Rowan")
LINES = ("Lite", "One", "Pro", "Max", "Trail", "Air")
TIERS = {
    "Lite": "Entry",
    "One": "Balanced",
    "Pro": "Performance",
    "Max": "Flagship",
    "Trail": "Balanced",
    "Air": "Performance",
}
FEATURES = {
    "Lite": "Simple everyday phone; large text mode; FM radio",
    "One": "All-round phone; side fingerprint reader; stereo speakers",
    "Pro": "Optical image stabilisation; night photography mode; telephoto lens",
    "Max": "Vapour cooling for long gaming sessions; fast wired charging; large screen",
    "Trail": "Rugged body for hiking and outdoor work; glove touch mode; torch",
    "Air": "Slim aluminium body; compact one-handed size; wireless earbuds pairing",
}
HEADER = [
    "Product ID",
    "Product Name",
    "Brand",
    "Price (INR)",
    "Storage (GB)",
    "RAM (GB)",
    "Battery (mAh)",
    "Main Camera (MP)",
    "Weight (g)",
    "Display Refresh (Hz)",
    "Processor Tier",
    "5G",
    "NFC",
    "Wireless Charging",
    "Dual SIM",
    "Water Resistance",
    "Warranty (months)",
    "Delivery (days)",
    "Stock Status",
    "Key Features",
]


def clean_rows() -> list[list]:
    pick = random.Random(7)  # noqa: S311 - reproducible test data, not security
    rows = []
    for brand in BRANDS:
        for line in LINES:
            for network in ("4G", "5G"):
                number = len(rows) + 1
                base = {"Lite": 9, "One": 15, "Pro": 29, "Max": 42, "Trail": 21, "Air": 34}[line]
                price = (base + pick.randint(0, 6) + (3 if network == "5G" else 0)) * 1000 - 1
                rows.append(
                    [
                        f"FX{number:03d}",
                        f"{brand} {line} {network}",
                        brand,
                        price,
                        pick.choice([64, 128, 256, 512]),
                        pick.choice([4, 6, 8, 12]),
                        pick.choice([4500, 5000, 5500, 6000, 7000]),
                        pick.choice([13, 48, 50, 108]),
                        150 + pick.randint(0, 80),
                        pick.choice([60, 90, 120, 144]),
                        TIERS[line],
                        "Yes" if network == "5G" else "No",
                        pick.choice(["Yes", "No", None]),
                        pick.choice(["Yes", "No", "No"]),
                        "Yes",
                        pick.choice(["IP52", "IP54", "IP67", "IP68", "IPX8", None]),
                        pick.choice([12, 18, 24]),
                        pick.choice([2, 3, 5]),
                        pick.choice(["In Stock", "In Stock", "In Stock", "Out of Stock"]),
                        FEATURES[line],
                    ]
                )
    return rows


def dirty_rows() -> list[list]:
    good = clean_rows()[0]

    def variant(**changes) -> list:
        names = {
            "id": 0,
            "name": 1,
            "brand": 2,
            "price": 3,
            "battery": 6,
            "nfc": 12,
            "ip": 15,
            "stock": 18,
        }
        row = list(good)
        for key, value in changes.items():
            row[names[key]] = value
        return row

    return [
        list(good),  # exact duplicate
        variant(price=11111),  # conflicting duplicate
        variant(id=None, name="Alder No ID"),  # no ID
        variant(id="FX901", name="Alder Zero Price", price=0),  # impossible price
        variant(id="FX902", name="Alder Text Price", price="call us"),  # unreadable price
        variant(id="FX903", name="Alder Odd Flags", nfc="maybe", ip="splash", stock="soon"),
        variant(id="FX904", name="Alder Units", price="₹12,499", battery="5000 mAh"),
    ]


def write(path: Path, rows: list[list]) -> Path:
    with pd.ExcelWriter(path) as writer:
        pd.DataFrame({"Note": ["Made-up test data"]}).to_excel(
            writer, sheet_name="Read me", index=False
        )
        pd.DataFrame(rows, columns=HEADER).to_excel(writer, sheet_name="Products", index=False)
    return path


if __name__ == "__main__":
    print(write(Path(sys.argv[1]), clean_rows()))
