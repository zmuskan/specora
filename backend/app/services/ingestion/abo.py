"""Adapter for Amazon Berkeley Objects: raw records in, catalogue rows out.

The records are multilingual and repeat across Amazon's country sites. This keeps one English
record per product, leaves out what is not for the shop, groups listings that are the same thing,
and keeps the untouched source record beside the normalised one. Every record is counted once in
the report, whether it was kept or not.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import html
import io
import json
import re
import tarfile
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.services.catalogue.kinds import kind_of
from app.services.catalogue.taxonomy import BY_CATEGORY
from app.services.ingestion.abo_attributes import COLOURS, Listing, extract
from app.services.ingestion.abo_taxonomy import categorise, exclusion

BASE_URL = "https://amazon-berkeley-objects.s3.amazonaws.com"
# The files this importer was written against.
FILES = {
    "abo-listings.tar": (
        f"{BASE_URL}/archives/abo-listings.tar",
        "b7f7ceacb328fa5ab6e143b88e1f948443a877cfc95b67ff09c8ebabd50644e3",
    ),
    "images.csv.gz": (f"{BASE_URL}/images/metadata/images.csv.gz", None),
}
SITES = ("amazon.in", "amazon.com", "amazon.co.uk", "amazon.ca", "amazon.com.au")
MAX_IMAGES = 8
CONTROL = re.compile(r"[\x00-\x1f\x7f\u200b-\u200f\u2028\u2029\ufeff]+")
NOT_ENGLISH = re.compile(r"[\u0400-\u04ff\u0590-\u06ff\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
# Offers and promises that were true of a shop in 2021, not of this one.
OFFER = re.compile(
    r"\bwarrant|\bguarantee|free returns?|\breturns? (?:for|within)"
    r"|customer (?:service|care|support)|@|\bcontact us|\brefund|free (?:shipping|delivery)"
    r"|\bprime\b|toll[- ]free|\bour (?:team|store)|best ?sell|\b\d{4}-\d{3}-\d{4}\b",
    re.I,
)
RENEWED = re.compile(r"[\[(]?\b(?:certified )?(?:renewed|refurbished)\b[\])]?", re.I)
BRANDS = {
    "amazonbasics": "Amazon Basics",
    "amazon basics": "Amazon Basics",
    "amazon basic": "Amazon Basics",
    "amazoncommercial": "AmazonCommercial",
    "amazon commercial": "AmazonCommercial",
    "umi": "Umi",
    "umi.": "Umi",
    "umi. by amazon": "Umi",
    "umi by amazon": "Umi",
    "umi. essentials": "Umi",
    "umi.essentials": "Umi",
    "umi essentials": "Umi",
    "umi. essential": "Umi",
    "eono": "Eono",
    "eono by amazon": "Eono",
    "eono essentials": "Eono",
    "pinzon by amazon": "Pinzon",
    "movian": "Movian",
    "urban living": "Urban Living",
    "jam and honey": "Jam & Honey",
    "rivet": "Rivet",
    "exacon": "Exacon",
    "starter": "Starter",
    "whole foods market": "Whole Foods Market",
    "wfm": "Whole Foods Market",
}
KNOWN_BRANDS = ("Pinzon", "Rivet", "Stone & Beam", "Solimo", "Ravenna Home", "Strathwood", "Umi")
CASE_TITLE = re.compile(r"^(?P<design>.+?\b(?:case|cover)\b.*?) for (?P<phone>.+)$", re.I)


@dataclass
class ParsedAbo:
    rows: list[dict[str, Any]]
    report: dict[str, Any]
    file_name: str
    file_sha256: str
    source: str = field(default="amazon-berkeley-objects")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def read_listings(path: Path) -> Iterator[dict[str, Any]]:
    """Records from the official archive, or from one JSON-lines file (.json or .json.gz)."""
    if path.suffix == ".tar":
        with tarfile.open(path) as archive:
            for member in sorted(archive.getmembers(), key=lambda m: m.name):
                if not (member.isfile() and member.name.endswith(".json.gz")):
                    continue
                handle = archive.extractfile(member)
                assert handle is not None
                with gzip.open(io.BufferedReader(handle), "rt", encoding="utf-8") as lines:
                    yield from (json.loads(line) for line in lines if line.strip())
        return
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as lines:
        yield from (json.loads(line) for line in lines if line.strip())


def read_images(path: Path) -> dict[str, tuple[str, int, int]]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as handle:
        return {
            row["image_id"]: (row["path"], int(row["width"]), int(row["height"]))
            for row in csv.DictReader(handle)
        }


def clean(text: str) -> str:
    text = html.unescape(re.sub(r"<[^>]{1,80}>", " ", text))
    return re.sub(r"\s+", " ", CONTROL.sub(" ", text)).strip(" -–|,")


def english(record: dict[str, Any], key: str) -> list[str]:
    """Distinct English values. Some are tagged English but written in another script."""
    values = (
        clean(str(v.get("value") or ""))
        for v in record.get(key) or []
        if str(v.get("language_tag") or "").startswith("en")
    )
    return [v for v in dict.fromkeys(values) if v and not NOT_ENGLISH.search(v)]


def product_type(record: dict[str, Any]) -> str:
    return str(((record.get("product_type") or [{}])[0] or {}).get("value") or "")


def _node(record: dict[str, Any]) -> str:
    return str(((record.get("node") or [{}])[0] or {}).get("node_name") or "")


def brand_of(record: dict[str, Any], title: str) -> str | None:
    names = english(record, "brand") or [
        clean(str(v.get("value") or "")) for v in record.get("brand") or []
    ]
    for name in names:
        name = re.sub(r"[(（].*$", "", name).strip()
        name = re.sub(r"^\[?amazon (?:brand|exclusive brand)\]?\s*[-–:]?\s*", "", name, flags=re.I)
        name = re.sub(r"\s+(?:by amazon(?:\.com)?|licensing|b2b)$", "", name, flags=re.I)
        name = re.sub(r"^brand\s*[-–:]\s*", "", name, flags=re.I)
        name = re.sub(r"^solimo$", "Solimo", name, flags=re.I)
        if name.lower() in ("unknown", "generic", "n/a"):
            name = next((b for b in KNOWN_BRANDS if b.lower() in title.lower()), "")
        if name and not NOT_ENGLISH.search(name):
            return BRANDS.get(name.lower(), name)[:80]
    return None


def name_of(title: str, brand: str) -> str:
    """The title without the brand, "Amazon Brand" and "(Renewed)", which are shown separately."""
    name = RENEWED.sub(" ", title)
    name = re.sub(r"^[\s\[(]*amazon brand[\s\])]*[-–:]?\s*", "", name.strip(), flags=re.I)
    spellings = [k for k, v in BRANDS.items() if v == brand] + [brand.lower()]
    for spelling in sorted(spellings, key=len, reverse=True):
        words = re.escape(spelling).replace(r"\ ", r"\s*")
        shorter = re.sub(rf"^{words}(?![a-z])[\s.,:–-]*", "", name, flags=re.I)
        if shorter != name and shorter:
            name = shorter
            break
    name = clean(re.sub(r"\(\s*\)", "", name))
    return name[:1].upper() + name[1:]


_COLOUR_WORDS = "|".join(pattern for _, pattern in COLOURS)
_VERSION = re.compile(
    rf"(?<![a-z])(?:{_COLOUR_WORDS}|light|dark|bright|pale|small|medium|large|x+-?large|xl|xxl|"
    r"twin|full|queen|king|california|single|double|standard|euro(?:pean)?|size|"
    r"pack|set|count|piece|pieces|of|inch(?:es)?|feet|foot|ft|cm|mm|meters?|metres?|lbs?|pounds?|"
    r"kg|watt|w|d|h|l|x|by)(?![a-z])|\d+(?:[.,/]\d+)?|[^a-z ]",
    re.I,
)


def family_of(brand: str, name: str) -> str | None:
    """What is left of a name once its colour, size and pack are taken out."""
    words = _VERSION.sub(" ", name.lower()).split()
    return f"{brand.lower()}|{' '.join(words)}"[:200] if len(words) >= 2 else None


def _listed_size(record: dict[str, Any]) -> str | None:
    sides = []
    for side in ("length", "width", "height"):
        value = ((record.get("item_dimensions") or {}).get(side) or {}).get("normalized_value")
        if not value or value.get("unit") != "inches" or not 0 < value["value"] < 600:
            return None
        sides.append(f"{round(value['value'] * 2.54, 1):g}")
    return " × ".join(sides) + " cm"


def _fields(record: dict[str, Any]) -> dict[str, str]:
    found = {
        key: values[0]
        for key in ("color", "material", "finish_type")
        if (values := english(record, key))
    }
    if weights := record.get("item_weight"):
        value = (weights[0] or {}).get("normalized_value") or {}
        if value.get("unit") == "pounds":
            found["item_weight_lb"] = str(value["value"])
    return found


def _richness(record: dict[str, Any]) -> tuple[int, int, int, str]:
    """Prefers the Indian site, then records with more English text and more pictures."""
    site = str(record.get("domain_name") or "")
    return (
        int(bool(english(record, "bullet_point"))),
        -SITES.index(site) if site in SITES else -len(SITES),
        len(english(record, "bullet_point")) + len(record.get("other_image_id") or []),
        str(record.get("item_id")),
    )


def _images(record: dict[str, Any], images: dict[str, tuple[str, int, int]]) -> list[dict]:
    ids = [record.get("main_image_id"), *(record.get("other_image_id") or [])]
    found = []
    for image_id in dict.fromkeys(i for i in ids if i):
        if image_id in images:
            path, width, height = images[image_id]
            found.append(
                {"url": f"{BASE_URL}/images/original/{path}", "width": width, "height": height}
            )
    return found[:MAX_IMAGES]


def _row(
    records: list[dict[str, Any]],
    title: str,
    category: str,
    images: dict[str, tuple[str, int, int]],
    phones: list[str] | None = None,
) -> dict[str, Any] | None:
    """One catalogue row. The first record supplies everything; the rest are listed beside it."""
    record = records[0]
    brand = brand_of(record, title)
    if not brand:
        return None
    lines = [b for b in english(record, "bullet_point") if not OFFER.search(b)]
    lines = [d for d in english(record, "product_description") if not OFFER.search(d)][:1] + lines
    fields = _fields(record)
    if phones:
        # The words of a printed design ("White Flower") are not the colour of the case, and the
        # text names one phone although the group fits many.
        lines = [b for b in lines if "fit" not in b.lower()]
        if fields.get("color", "others").lower() == "others":
            fields["color"] = ""
    item = Listing(title, lines, fields)
    wanted = BY_CATEGORY[category].attributes
    if phones:
        wanted = tuple(k for k in wanted if k != "colour" or fields["color"])
    attributes, sources = extract(item, wanted)
    if RENEWED.search(title):
        attributes["condition"], sources["condition"] = "Renewed", title[:240]
    if phones:
        attributes["compatible_with"] = ", ".join(phones)
        sources["compatible_with"] = f"Titles of {len(records)} listings with this design"
    if not {"width_cm", "height_cm"} & attributes.keys() and (size := _listed_size(record)):
        attributes["listed_size"] = size
        sources["listed_size"] = "item_dimensions: length, width, height, converted from inches"
    numbers = [v.get("value") for v in record.get("model_number") or [] if v.get("value")]
    if numbers and not phones:
        attributes["model_number"] = clean(str(numbers[0]))[:80]
        sources["model_number"] = "model_number"
    years = [v.get("value") for v in record.get("model_year") or [] if v.get("value")]
    if years and 1990 <= int(years[0]) <= 2022:
        attributes["model_year"], sources["model_year"] = int(years[0]), "model_year"
    name = name_of(title, brand)
    if len(name) < 3:
        return None
    pictures = _images(record, images)
    return {
        "external_product_id": str(record["item_id"]),
        "brand": brand,
        "model_name": name[:500],
        "title": f"{brand} {name}"[:500],
        "category": category,
        "kind": kind_of(category, title, product_type(record)),
        "description": "\n".join(lines) or None,
        "price": None,
        "availability": "unknown",
        "image_url": pictures[0]["url"] if pictures else None,
        "images": pictures,
        "attributes": attributes,
        "attribute_sources": sources,
        "family": None if phones else family_of(brand, name),
        "source_url": f"https://www.{record['domain_name']}/dp/{record['item_id']}",
        "product_type": product_type(record),
        "record": record,
        "grouped_ids": sorted({str(r["item_id"]) for r in records[1:]} - {str(record["item_id"])}),
    }


def parse(listings: Path, image_index: Path) -> ParsedAbo:
    images = read_images(image_index)
    outcome: Counter[str] = Counter()
    left_out_types: Counter[str] = Counter()
    by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in read_listings(listings):
        outcome["records"] += 1
        if not re.fullmatch(r"[A-Z0-9]{10}", str(record.get("item_id") or "")):
            outcome["invalid_identifier"] += 1
        elif not english(record, "item_name"):
            outcome["no_english_title"] += 1
        elif record.get("main_image_id") not in images:
            outcome["no_picture"] += 1
        else:
            by_id[record["item_id"]].append(record)

    groups: dict[tuple, list[tuple[dict, str, str | None]]] = defaultdict(list)
    for repeats in by_id.values():
        outcome["same_product_other_site"] += len(repeats) - 1
        record = max(repeats, key=_richness)
        title, kind = english(record, "item_name")[0], product_type(record)
        if reason := exclusion(kind, title, _node(record)):
            outcome[reason] += 1
            if reason == "product_type_not_in_scope":
                left_out_types[kind] += 1
            continue
        category = categorise(kind, title)
        if category is None:
            outcome["kind_of_product_unclear"] += 1
            continue
        case = CASE_TITLE.match(title) if kind == "CELLULAR_PHONE_CASE" else None
        if case:
            groups[(category, "design", case["design"].lower())].append(
                (record, title, case["phone"].strip())
            )
        else:
            bare = re.sub(r"\W+", " ", RENEWED.sub(" ", title)).strip().lower()
            colour = " ".join(english(record, "color")[:1]).lower()
            groups[(category, bare, colour)].append((record, title, None))

    rows = []
    for key, members in groups.items():
        members.sort(key=lambda m: (not RENEWED.search(m[1]), _richness(m[0])), reverse=True)
        phones = None
        title, category = members[0][1], key[0]
        if len(members) > 1 and key[1] == "design":
            phones = sorted({m[2] for m in members if m[2]})
            title = CASE_TITLE.match(title)["design"]  # type: ignore[index]
        row = _row([m[0] for m in members], title, category, images, phones)
        if row is None:
            outcome["no_brand_or_name"] += len(members)
            continue
        outcome["kept"] += 1
        outcome["grouped_phone_case_design" if phones else "same_title_and_colour"] += (
            len(members) - 1
        )
        rows.append(row)
    rows.sort(key=lambda r: r["external_product_id"])

    counts = Counter(r["category"] for r in rows)
    coverage = {
        c: {
            k: sum(k in r["attributes"] for r in rows if r["category"] == c)
            for k in BY_CATEGORY[c].attributes
        }
        for c in counts
    }
    return ParsedAbo(
        rows,
        {
            "rows_total": outcome["records"],
            "rows_accepted": len(rows),
            "outcome": dict(outcome),
            "kinds": dict(Counter(r["kind"] or "not_named" for r in rows).most_common()),
            "categories": dict(counts.most_common()),
            "attribute_coverage": coverage,
            "types_left_out": dict(left_out_types.most_common(60)),
            "with_pictures": sum(bool(r["images"]) for r in rows),
            "with_several_pictures": sum(len(r["images"]) > 1 for r in rows),
            "with_description": sum(bool(r["description"]) for r in rows),
            "with_price": 0,
        },
        listings.name,
        sha256(listings),
    )
