"""Read and validate the owner's catalogue workbook without inventing anything.

Unknown stays unknown: a blank, unreadable or impossible value becomes None and is reported.
A row is rejected only when it cannot be identified (no ID, name or brand, or a repeated ID).
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pandas as pd

from app.services.ranking.preferences import PROCESSOR_SCORES

# Normalised header -> field. The first group is what the original workbook uses.
HEADERS = {
    "productid": "external_product_id",
    "productname": "title",
    "brand": "brand",
    "priceinr": "price",
    "stockstatus": "availability",
    "processortier": "processor_tier",
    "waterresistance": "water_resistance",
    "keyfeatures": "description",
    "storagegb": "storage_gb",
    "ramgb": "ram_gb",
    "batterymah": "battery_mah",
    "maincameramp": "main_camera_mp",
    "weightg": "weight_g",
    "displayrefreshhz": "refresh_rate",
    "warrantymonths": "warranty_months",
    "deliverydays": "delivery_days",
    "5g": "supports_5g",
    "nfc": "supports_nfc",
    "wirelesscharging": "wireless_charging",
    "dualsim": "dual_sim",
    "imageurl": "image_url",
    # Optional richer columns.
    "processor": "processor",
    "displaysizeinches": "display_size",
    "displaysize": "display_size",
    "operatingsystem": "operating_system",
    "os": "operating_system",
}
REQUIRED = {"external_product_id", "title", "brand", "price", "availability"}

# Plausible ranges. A value outside is treated as an entry error and reported, not corrected.
RANGES = {
    "price": (500, 1_000_000),
    "ram_gb": (0.25, 64),
    "storage_gb": (1, 4096),
    "battery_mah": (500, 30_000),
    "main_camera_mp": (0.1, 400),
    "weight_g": (50, 1000),
    "refresh_rate": (24, 480),
    "display_size": (1, 15),
    "warranty_months": (0, 120),
    "delivery_days": (0, 120),
}
BOOLEANS = {"supports_5g", "supports_nfc", "wireless_charging", "dual_sim"}
BOOLEAN_VALUES = {
    **dict.fromkeys(("yes", "true", "1", "1.0", "y", "supported"), True),
    **dict.fromkeys(("no", "false", "0", "0.0", "n", "not supported", "unsupported"), False),
}
STOCK_VALUES = {
    **dict.fromkeys(("in stock", "available", "yes", "low stock", "limited stock"), "in_stock"),
    **dict.fromkeys(("out of stock", "unavailable", "no", "sold out"), "out_of_stock"),
}
BLANKS = {"", "nan", "none", "null", "n/a", "na", "-", "unknown", "not listed", "<na>"}
NO_RATING = {"no", "none", "not rated", "no rating"}


class CatalogueError(ValueError):
    """The file cannot be used at all."""


@dataclass
class ParsedCatalogue:
    sheet: str
    sheets: list[str]
    file_name: str
    file_sha256: str
    rows: list[dict[str, Any]] = field(default_factory=list)
    report: dict[str, Any] = field(default_factory=dict)


def _clean(value: Any) -> str | None:
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return None if text.lower() in BLANKS else text


def parse_number(value: Any) -> float | None:
    """Read 14999, "₹14,999", "5000 mAh" or "1 TB". Raises ValueError if unreadable."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    match = re.fullmatch(
        r"(?:₹|rs\.?|inr)?\s*(-?\d[\d,]*(?:\.\d+)?)\s*"
        r"(gb|tb|mah|mp|g|grams?|hz|months?|days?|inch(?:es)?|\")?",
        str(value).strip().lower(),
    )
    if not match:
        raise ValueError(f"not a number: {value!r}")
    number = float(match.group(1).replace(",", ""))
    return number * 1024 if match.group(2) == "tb" else number


def parse_ip(value: str) -> tuple[str, int | None, int | None]:
    """ "ip 68" -> ("IP68", 6, 8); "IPX8" -> ("IPX8", None, 8)."""
    rating = value.upper().replace(" ", "").replace("-", "")
    match = re.fullmatch(r"IP([0-6X])([0-9X])", rating)
    if not match:
        raise ValueError(f"not an IP rating: {value!r}")
    dust, water = (None if digit == "X" else int(digit) for digit in match.groups())
    return rating, dust, water


def valid_image_url(value: str) -> bool:
    parts = urlparse(value)
    return parts.scheme == "https" and bool(parts.netloc) and " " not in value


def _find_sheet(book: pd.ExcelFile) -> tuple[str, dict[str, str]]:
    for sheet in book.sheet_names:
        columns = pd.read_excel(book, sheet_name=sheet, nrows=0).columns
        mapping = {
            str(c): HEADERS[key]
            for c in columns
            if (key := re.sub(r"[^a-z0-9]", "", str(c).lower())) in HEADERS
        }
        if REQUIRED <= set(mapping.values()):
            return str(sheet), mapping
    raise CatalogueError(
        "No sheet has the required columns: Product ID, Product Name, Brand, Price (INR), "
        f"Stock Status. Sheets found: {book.sheet_names}"
    )


def read_catalogue(path: Path) -> ParsedCatalogue:
    if not path.exists():
        raise CatalogueError(f"Catalogue not found at {path}.")
    try:
        workbook = pd.ExcelFile(path, engine="openpyxl")
    except Exception as error:
        raise CatalogueError(f"{path.name} is not a readable .xlsx workbook.") from error
    with workbook as book:
        sheet, mapping = _find_sheet(book)
        frame = pd.read_excel(book, sheet_name=sheet, dtype=object).dropna(how="all")
        sheets = [str(name) for name in book.sheet_names]

    parsed = ParsedCatalogue(
        sheet, sheets, path.name, hashlib.sha256(path.read_bytes()).hexdigest()
    )
    extras = [str(c) for c in frame.columns if str(c) not in mapping]
    rejected: list[dict[str, Any]] = []
    problems: list[dict[str, Any]] = []
    seen: dict[str, dict[str, Any]] = {}

    for index, raw in zip(frame.index, frame.to_dict("records"), strict=True):
        line = int(index) + 2  # spreadsheet row number, counting the header
        raw = {str(k): v for k, v in raw.items()}
        row: dict[str, Any] = dict.fromkeys(HEADERS.values())

        def problem(name: str, value: Any, why: str, line: int = line) -> None:
            problems.append({"row": line, "field": name, "value": str(value), "problem": why})

        for column, name in mapping.items():
            text = _clean(raw[column])
            if text is None:
                continue
            if name in RANGES:
                try:
                    number = parse_number(raw[column])
                except ValueError:
                    problem(name, text, "unreadable number, kept as unknown")
                    continue
                low, high = RANGES[name]
                if not low <= number <= high:
                    problem(name, text, f"outside {low} to {high}, kept as unknown")
                    continue
                row[name] = number
            elif name in BOOLEANS:
                row[name] = BOOLEAN_VALUES.get(text.lower())
                if row[name] is None:
                    problem(name, text, "not a yes or no value, kept as unknown")
            elif name == "availability":
                row[name] = STOCK_VALUES.get(text.lower())
                if row[name] is None:
                    problem(name, text, "unrecognised stock status, kept as unknown")
            elif name == "water_resistance":
                if text.lower() in NO_RATING:
                    row[name] = "Not rated"
                    continue
                try:
                    row[name], row["ip_dust"], row["ip_water"] = parse_ip(text)
                except ValueError:
                    problem(name, text, "not an IP rating, kept as unknown")
            elif name == "image_url":
                if valid_image_url(text):
                    row[name] = text
                else:
                    problem(name, text, "not an https image address, dropped")
            else:
                row[name] = text

        missing = [n for n in ("external_product_id", "title", "brand") if not row[n]]
        if missing:
            rejected.append({"row": line, "reason": f"missing {', '.join(missing)}"})
            continue
        identifier = row["external_product_id"]
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", identifier):
            rejected.append({"row": line, "reason": f"invalid product ID {identifier!r}"})
            continue
        if identifier in seen:
            same = all(seen[identifier].get(k) == v for k, v in row.items())
            kind = "exact duplicate" if same else "conflicting duplicate"
            rejected.append({"row": line, "reason": f"{kind} of product ID {identifier}"})
            continue

        brand, title = row["brand"], row["title"]
        prefix = brand.lower() + " "
        row["model_name"] = title[len(prefix) :] if title.lower().startswith(prefix) else title
        row["availability"] = row["availability"] or "unknown"
        row["additional_attributes"] = {
            c: text for c in extras if (text := _clean(raw[c])) is not None
        }
        row["source_row"] = line
        seen[identifier] = row

    parsed.rows = list(seen.values())
    if not parsed.rows:
        raise CatalogueError("The catalogue has no usable rows.")

    present = [name for name in dict.fromkeys(mapping.values()) if name in parsed.rows[0]]
    total = len(parsed.rows)
    missing_counts = {
        name: sum(r[name] in (None, "unknown") for r in parsed.rows) for name in present
    }
    tiers = Counter(r["processor_tier"] for r in parsed.rows if r["processor_tier"])
    parsed.report = {
        "sheet": sheet,
        "rows_read": len(frame),
        "rows_accepted": total,
        "rows_rejected": len(rejected),
        "rejected": rejected,
        "value_problems": problems,
        "missing_values": {
            k: {"count": v, "percent": round(100 * v / total, 1)} for k, v in missing_counts.items()
        },
        "numeric_ranges": {
            name: [min(values), max(values)]
            for name in RANGES
            if (values := [r[name] for r in parsed.rows if r[name] is not None])
        },
        "brands": dict(Counter(r["brand"] for r in parsed.rows).most_common()),
        "availability": dict(Counter(r["availability"] for r in parsed.rows)),
        "processor_tiers": dict(tiers),
        "unranked_processor_tiers": sorted(t for t in tiers if t.lower() not in PROCESSOR_SCORES),
        "columns_not_recognised": extras,
        "columns_absent": sorted(set(HEADERS.values()) - set(mapping.values())),
    }
    return parsed
