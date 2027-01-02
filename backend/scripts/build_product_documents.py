"""Rebuild searchable documents: python -m scripts.build_product_documents"""

from app.db.session import session_factory
from app.services.ingestion.pipeline import build_documents

if __name__ == "__main__":
    with session_factory().begin() as db:
        print(build_documents(db))
