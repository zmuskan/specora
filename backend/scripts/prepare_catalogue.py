"""Write the validated, normalised rows to CSV for review. The same input gives the same output.

python -m scripts.prepare_catalogue ../data/catalogue.xlsx ../data/catalogue.clean.csv
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from app.services.ingestion.catalogue_file import CatalogueError, read_catalogue

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path("../data/catalogue.xlsx"))
    parser.add_argument("output", type=Path, nargs="?", default=Path("../data/catalogue.clean.csv"))
    args = parser.parse_args()
    try:
        parsed = read_catalogue(args.path)
    except CatalogueError as error:
        sys.exit(str(error))
    frame = pd.DataFrame(parsed.rows).sort_values("external_product_id")
    frame.to_csv(args.output, index=False)
    print(f"Wrote {len(frame)} rows to {args.output}. Rejected {parsed.report['rows_rejected']}.")
