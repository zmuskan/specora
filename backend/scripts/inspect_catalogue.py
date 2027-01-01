"""Report the quality of a catalogue workbook without changing anything.

python -m scripts.inspect_catalogue ../data/catalogue.xlsx
"""

import argparse
import json
import sys
from pathlib import Path

from app.services.ingestion.catalogue_file import CatalogueError, read_catalogue

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path("../data/catalogue.xlsx"))
    try:
        parsed = read_catalogue(parser.parse_args().path)
    except CatalogueError as error:
        sys.exit(str(error))
    print(json.dumps(parsed.report, indent=2, ensure_ascii=False))
