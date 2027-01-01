"""Download and import Amazon Berkeley Objects, then update documents and embeddings.

python -m scripts.import_abo ../data/abo --download
python -m scripts.import_abo ../data/abo --report-only      # read and count, change nothing
python -m scripts.import_abo --sample --keep-samples      # the records kept in this repository

Safe to run again. The made-up sample phones are deleted once real products are in.
"""

import argparse
import json
import sys
import urllib.request
from pathlib import Path

from sqlalchemy import func, select

from app.db.session import session_factory
from app.models import Product
from app.services.catalogue.sources import DEMO_SOURCE, source
from app.services.ingestion.abo import FILES, ParsedAbo, parse, sha256
from app.services.ingestion.pipeline import (
    build_documents,
    build_embeddings,
    import_records,
    remove_source,
)
from app.services.retrieval.embeddings import EmbeddingUnavailable, get_embedding_provider

SAMPLE = Path(__file__).resolve().parents[2] / "data" / "abo-sample"


def download(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, (url, _) in FILES.items():
        target = folder / name
        if not target.exists():
            part = target.with_suffix(".part")
            urllib.request.urlretrieve(url, part)  # noqa: S310 - a fixed https address
            part.rename(target)


def read_archive(folder: Path, fetch: bool) -> ParsedAbo:
    """The whole dataset, once its files are known to be the ones this importer was checked with."""
    if fetch:
        download(folder)
    for name, (url, expected) in FILES.items():
        path = folder / name
        if not path.exists():
            sys.exit(f"{path} is missing. Use --download, or fetch it from {url}")
        if expected and sha256(path) != expected:
            sys.exit(f"{path} is not the file this importer was checked against.")

    return parse(folder / "abo-listings.tar", folder / "images.csv.gz")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path("../data/abo"))
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--sample", action="store_true", help="use the records in data/abo-sample")
    parser.add_argument("--keep-samples", action="store_true", help="keep the made-up phones")
    parser.add_argument("--skip-embeddings", action="store_true")
    args = parser.parse_args()
    if args.sample:
        parsed = parse(SAMPLE / "listings.jsonl.gz", SAMPLE / "images.csv.gz")
    else:
        parsed = read_archive(args.folder, args.download)
    if args.report_only:
        print(json.dumps(parsed.report, indent=2))
        return
    if not parsed.rows:
        sys.exit("No usable products were found, so nothing was changed.")
    with session_factory().begin() as db:
        held = db.scalar(
            select(func.count()).where(Product.source == parsed.source, Product.is_active)
        )
        if args.sample and held > len(parsed.rows):
            sys.exit(f"This database already holds {held:,} of these products, not just a sample.")
        result: dict = {
            "credit": source(parsed.source).credit,
            "outcome": parsed.report["outcome"],
            "products": import_records(db, parsed),
        }
        if not args.keep_samples:
            result["sample_phones_removed"] = remove_source(db, DEMO_SOURCE)
        result["documents"] = build_documents(db)
    provider = get_embedding_provider()
    if provider and not args.skip_embeddings:
        try:
            with session_factory().begin() as db:
                result["embeddings"] = build_embeddings(db, provider)
        except EmbeddingUnavailable as error:
            result["embeddings"] = f"{error}. Word search works; run build_embeddings later."
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
