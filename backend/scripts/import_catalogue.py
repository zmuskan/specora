"""Import the catalogue, then update documents and embeddings. Safe to run again.

python -m scripts.import_catalogue ../data/catalogue.xlsx
"""

import argparse
import json
import sys
from pathlib import Path

from app.core.config import get_settings
from app.db.session import session_factory
from app.services.ingestion.catalogue_file import CatalogueError, read_catalogue
from app.services.ingestion.pipeline import build_documents, build_embeddings, import_catalogue
from app.services.retrieval.embeddings import EmbeddingUnavailable, get_embedding_provider

TEST_SOURCE = "test-fixture"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path("../data/catalogue.xlsx"))
    parser.add_argument("--source", default="owner-catalogue", help="provenance label")
    parser.add_argument("--skip-embeddings", action="store_true")
    args = parser.parse_args()
    if args.source == TEST_SOURCE and get_settings().app_env == "production":
        sys.exit("Test fixtures cannot be imported in production.")
    try:
        parsed = read_catalogue(args.path)
    except CatalogueError as error:
        sys.exit(str(error))

    with session_factory().begin() as db:
        result = {
            "rows": {k: v for k, v in parsed.report.items() if k.startswith("rows_")},
            "products": import_catalogue(db, parsed, args.source),
            "documents": build_documents(db),
        }
    # A separate transaction: a model problem must not undo a good catalogue import.
    provider = get_embedding_provider()
    if provider and not args.skip_embeddings:
        try:
            with session_factory().begin() as db:
                result["embeddings"] = build_embeddings(db, provider)
        except EmbeddingUnavailable as error:
            result["embeddings"] = f"{error}. Lexical search works; run build_embeddings later."
    print(json.dumps(result, indent=2))
    for name in ("rejected", "value_problems"):
        for item in parsed.report[name]:
            print(name, item, file=sys.stderr)
    if parsed.report["unranked_processor_tiers"]:
        print(
            "Processor tiers with no ranking score:",
            parsed.report["unranked_processor_tiers"],
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
