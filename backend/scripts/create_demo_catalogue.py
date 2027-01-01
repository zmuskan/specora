"""Create the demonstration catalogue: made-up phones for running the shop without the real file.

Brands are tree names and IDs start with FX, so a record can never be mistaken for a real phone.
The website labels them as sample records on every page.

    python -m scripts.create_demo_catalogue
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
# (RAM, storage, battery, camera, refresh rate, lowest weight) choices for each line.
SPECS = {
    "Lite": ((4, 6), (64, 128), (5000, 5500), (13, 48), (60, 90), 175),
    "One": ((6, 8), (128, 256), (5000, 5500), (48, 50), (90, 120), 180),
    "Pro": ((8, 12), (256, 512), (4500, 5000), (50, 108), (120, 144), 185),
    "Max": ((12, 16), (256, 512), (5000, 6000), (50, 108), (120, 144), 205),
    "Trail": ((6, 8), (128, 256), (6000, 7000), (48, 50), (60, 90), 215),
    "Air": ((8, 12), (128, 256), (4000, 4500), (50, 50), (90, 120), 150),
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
                ram, storage, battery, camera, refresh, weight = SPECS[line]
                price = (base + pick.randint(0, 6) + (3 if network == "5G" else 0)) * 1000 - 1
                rows.append(
                    [
                        f"FX{number:03d}",
                        f"{brand} {line} {network}",
                        brand,
                        price,
                        pick.choice(storage),
                        pick.choice(ram),
                        pick.choice(battery),
                        pick.choice(camera),
                        weight + pick.randint(0, 14),
                        pick.choice(refresh),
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


def write(path: Path, rows: list[list]) -> Path:
    with pd.ExcelWriter(path) as writer:
        pd.DataFrame({"Note": ["Made-up sample phones. Not real products."]}).to_excel(
            writer, sheet_name="Read me", index=False
        )
        pd.DataFrame(rows, columns=HEADER).to_excel(writer, sheet_name="Products", index=False)
    return path


if __name__ == "__main__":
    print(
        write(
            Path(sys.argv[1] if len(sys.argv) > 1 else "../data/demo-catalogue.xlsx"), clean_rows()
        )
    )
