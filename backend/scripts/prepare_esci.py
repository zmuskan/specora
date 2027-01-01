"""Prepare a smartphone retrieval benchmark from the Amazon Shopping Queries Dataset (ESCI).

Official source: https://github.com/amazon-science/esci-data (Apache-2.0).
The output is a research benchmark. It is never loaded into the shop's database.

    python -m scripts.prepare_esci --download
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.request
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

COMMIT = "7916cdf6ab75a462e77f20ab40428a10923998d5"
BASE = (
    "https://media.githubusercontent.com/media/amazon-science/esci-data/"
    f"{COMMIT}/shopping_queries_dataset"
)
EXAMPLES = "shopping_queries_dataset_examples.parquet"
PRODUCTS = "shopping_queries_dataset_products.parquet"

EXAMPLE_COLUMNS = {
    "example_id",
    "query",
    "query_id",
    "product_id",
    "product_locale",
    "esci_label",
    "small_version",
    "large_version",
    "split",
}
PRODUCT_COLUMNS = {
    "product_id",
    "product_title",
    "product_description",
    "product_bullet_point",
    "product_brand",
    "product_color",
    "product_locale",
}
LABELS = {"E", "S", "C", "I"}

# A query is a smartphone query when it names a phone or a phone line ...
PHONE_QUERY = re.compile(
    r"\b(smart ?phones?|cell ?phones?|mobile phones?|android phones?|phones? unlocked|"
    r"unlocked phones?|iphone|galaxy (?:s|a|z|j|m|note) ?\d*\w*|google pixel|pixel \d\w*|"
    r"oneplus|one plus|moto ?[gez]\w*|motorola (?:phone|edge|one|razr)|xiaomi|redmi|realme|"
    r"nokia|blackberry|flip phones?|5g phones?|lg (?:stylo|v\d+|g\d+|k\d+)\w*)\b",
    re.I,
)
# ... and does not ask for something used with a phone, or for another device.
NOT_PHONE = re.compile(
    r"\b(cases?|covers?|chargers?|charging|cables?|cords?|holders?|mounts?|stands?|screen|"
    r"protectors?|glass|batter(?:y|ies)|adapters?|headphones?|ear ?(?:buds?|phones?|pods?)|"
    r"airpods?|head ?sets?|watch|bands?|straps?|wallets?|grips?|rings?|sockets?|pop ?sockets?|"
    r"tripods?|lens|lenses|gimbal|stylus|pens?|sim|cards?|tablets?|tab|ipad|buds|docks?|"
    r"speakers?|skins?|stickers?|decals?|parts?|replacement|repair|tools?|kits?|armband|"
    r"lanyard|belt|clip|pouch|bags?|purse|toys?|car|bluetooth|wireless|jack|dongle|lightning|"
    r"usb|printer|projector|keyboard|controller|fan|light|flash|memory|sd|storage|"
    r"otg|hdmi|converter|amplifier|booster|antenna|signal|accessor(?:y|ies)|box|stickers|"
    r"landline|cordless|home phones?|desk phones?|kids?|books?|manual|guide|dummies|for dummies|"
    r"shirts?|games?|power ?bank|magsafe|magnetic|dock|hub|tv|camera lens|selfie|remote)\b",
    re.I,
)

# Product-title patterns used to confirm that a query's Exact products are handsets.
HANDSET_TITLE = re.compile(
    r"\b(smart ?phones?|cell ?phones?|mobile phones?|unlocked|\d+ ?gb|sim[- ]free|prepaid|"
    r"renewed|refurbished|android|verizon|at&t|t-mobile|sprint|tracfone)\b",
    re.I,
)
ACCESSORY_TITLE = re.compile(
    r"\b(cases?|covers?|protectors?|compatible|cables?|chargers?|holders?|mounts?|stands?|"
    r"designed for|replacement|digitizer|adapters?|earbuds|headphones?|headset|watch|"
    r"smartwatch|bands?|lens|tripod|skin|stickers?|wallet|for (?:apple |samsung )?"
    r"(?:iphone|galaxy|samsung|google|pixel|moto|lg))\b",
    re.I,
)
MIN_HANDSET_SHARE = 0.5


def is_handset_title(title: str) -> bool:
    return bool(HANDSET_TITLE.search(title)) and not ACCESSORY_TITLE.search(title)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def is_phone_query(query: str) -> bool:
    return bool(PHONE_QUERY.search(query)) and not NOT_PHONE.search(query)


def check_schema(path: Path, expected: set[str]) -> None:
    missing = expected - set(pq.read_schema(path).names)
    if missing:
        raise SystemExit(f"{path.name} is missing expected columns: {sorted(missing)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("../data/esci/raw"))
    parser.add_argument("--out", type=Path, default=Path("../data/esci/smartphone"))
    parser.add_argument("--locale", default="us")
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    args.raw.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)

    for name in (EXAMPLES, PRODUCTS):
        if not (args.raw / name).exists():
            if not args.download:
                raise SystemExit(f"{args.raw / name} not found. Pass --download to fetch it.")
            urllib.request.urlretrieve(f"{BASE}/{name}", args.raw / name)  # noqa: S310
    check_schema(args.raw / EXAMPLES, EXAMPLE_COLUMNS)
    check_schema(args.raw / PRODUCTS, PRODUCT_COLUMNS)

    examples = pd.read_parquet(args.raw / EXAMPLES, columns=sorted(EXAMPLE_COLUMNS))
    report: dict = {
        "source": "https://github.com/amazon-science/esci-data",
        "commit": COMMIT,
        "sha256": {name: sha256(args.raw / name) for name in (EXAMPLES, PRODUCTS)},
        "judgements_all_locales": len(examples),
        "judgements_by_locale": examples["product_locale"].value_counts().to_dict(),
        "locale_used": args.locale,
    }
    unknown = set(examples["esci_label"].unique()) - LABELS
    if unknown:
        raise SystemExit(f"Unexpected relevance labels: {sorted(unknown)}")

    local = examples[examples["product_locale"] == args.locale]
    report["queries_in_locale"] = int(local["query_id"].nunique())
    queries = local.drop_duplicates("query_id")[["query_id", "query", "split"]]
    queries = queries[queries["query"].map(is_phone_query)]
    judged = local[local["query_id"].isin(queries["query_id"])]

    # A query with nothing relevant cannot be scored.
    relevant = judged[judged["esci_label"].isin(["E", "S"])]["query_id"].unique()
    report["phone_queries_matched"] = len(queries)
    report["phone_queries_without_exact_or_substitute"] = len(queries) - len(relevant)
    queries = queries[queries["query_id"].isin(relevant)].sort_values("query_id")
    judged = judged[judged["query_id"].isin(relevant)].sort_values(["query_id", "product_id"])

    table = pq.read_table(
        args.raw / PRODUCTS,
        columns=sorted(PRODUCT_COLUMNS),
        filters=[
            ("product_locale", "=", args.locale),
            ("product_id", "in", judged["product_id"].unique().tolist()),
        ],
    )
    products = table.to_pandas().drop_duplicates("product_id").sort_values("product_id")
    judged = judged[judged["product_id"].isin(products["product_id"])]

    # Second filter: at least half of the query's Exact products must be titled like handsets.
    # It reads labels only to decide which queries are about phones, never to score a system.
    titles = products.set_index("product_id")["product_title"].fillna("")
    exact = judged[judged["esci_label"] == "E"]
    share = exact["product_id"].map(titles).map(is_handset_title).groupby(exact["query_id"]).mean()
    kept = set(share[share >= MIN_HANDSET_SHARE].index)
    report["phone_queries_removed_not_handsets"] = len(queries) - len(kept)
    queries = queries[queries["query_id"].isin(kept)]
    judged = judged[judged["query_id"].isin(kept)]
    # Products judged for the removed queries (cases, chargers and so on) stay as distractors.
    report["products_judged_for_kept_queries"] = int(judged["product_id"].nunique())

    report.update(
        queries_kept={k: int(v) for k, v in queries["split"].value_counts().items()},
        judgements_kept={k: int(v) for k, v in judged["split"].value_counts().items()},
        labels_kept={k: int(v) for k, v in judged["esci_label"].value_counts().items()},
        products_kept=len(products),
        products_without_description=int(products["product_description"].isna().sum()),
        products_without_bullets=int(products["product_bullet_point"].isna().sum()),
        split_method="ESCI's own train and test split; no query is in both",
        queries_in_both_splits=int(judged.groupby("query_id")["split"].nunique().gt(1).sum()),
    )
    columns = ["query_id", "query", "product_id", "esci_label", "split"]
    judged[columns].to_parquet(args.out / "judgements.parquet", index=False)
    products.to_parquet(args.out / "products.parquet", index=False)
    (args.out / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
