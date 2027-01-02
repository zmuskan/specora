"""Choose the few hundred unmodified Amazon Berkeley Objects records kept in data/abo-sample.

python -m scripts.make_abo_sample ../data/abo

They are real records (CC BY 4.0, see data/abo-sample/README.md) used by the tests and the
evaluation: every record a person would expect on each shelf, and some that must be left out.
The same archive always gives the same sample.
"""

import csv
import gzip
import io
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from app.services.ingestion.abo import english, parse, read_images, read_listings
from scripts.import_abo import SAMPLE

PER_KIND = 4
MORE = {
    "headphones": 24,
    "speaker": 14,
    "coffee-maker": 16,
    "kettle": 8,
    "desk": 14,
    "light-bulb": 12,
}
NAMED = {"B07P5LMG21", "B0857JM2NC", "B0857JWY13", "B0853QJ6VS"}  # the chairs the site pictures
LEFT_OUT = 40
CASE_DESIGNS = 4


def write(path: Path, text: str) -> None:
    with path.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as packed:
        packed.write(text.encode())


def main() -> None:
    folder = Path(sys.argv[1])
    listings, index = folder / "abo-listings.tar", folder / "images.csv.gz"
    rows = parse(listings, index).rows
    shelves = defaultdict(list)
    for row in rows:
        shelves[row["category"], row["kind"]].append(row)
    wanted: set[str] = set(NAMED)
    for (_, kind), members in sorted(shelves.items(), key=lambda s: (s[0][0], s[0][1] or "")):
        members.sort(key=lambda r: (-len(r["attributes"]), r["external_product_id"]))
        full = [r for r in members if len(r["grouped_ids"]) <= CASE_DESIGNS]
        # The fullest records, and one of the barest, which has to work too.
        for row in full[: MORE.get(kind, PER_KIND) - 1] + full[-1:]:
            wanted |= {row["external_product_id"], *row["grouped_ids"]}
    kept = {r["external_product_id"] for r in rows} | {i for r in rows for i in r["grouped_ids"]}

    records, left_out, pictures = [], defaultdict(int), set()
    for record in read_listings(listings):
        if record["item_id"] not in wanted:
            kind = (record.get("product_type") or [{}])[0].get("value", "")
            plain = english(record, "item_name") and re.match(
                r"SHOES|SANDAL|SHIRT|GROCERY|HAT|RING|BOOT", kind
            )
            if record["item_id"] in kept or not plain or left_out[kind] >= LEFT_OUT // 8:
                continue
            left_out[kind] += 1
        records.append(record)
        pictures |= {record.get("main_image_id"), *(record.get("other_image_id") or [])}
    SAMPLE.mkdir(parents=True, exist_ok=True)
    lines = (json.dumps(r, ensure_ascii=False, sort_keys=True) for r in records)
    write(SAMPLE / "listings.jsonl.gz", "\n".join(lines) + "\n")
    table = io.StringIO()
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(["image_id", "height", "width", "path"])
    for key, (path, width, height) in sorted(read_images(index).items()):
        if key in pictures:
            writer.writerow([key, height, width, path])
    write(SAMPLE / "images.csv.gz", table.getvalue())
    print(f"{len(records)} records, {len(pictures)} pictures")


if __name__ == "__main__":
    main()
