"""Embed new or changed documents only: python -m scripts.build_embeddings [--download-only]"""

import sys

from app.core.config import get_settings
from app.db.session import session_factory
from app.services.ingestion.pipeline import build_embeddings
from app.services.retrieval.embeddings import download_model, get_embedding_provider

if __name__ == "__main__":
    settings = get_settings()
    if "--download-only" in sys.argv:
        args = (settings.embedding_model, settings.embedding_revision, settings.model_cache_dir)
        print(download_model(*args))
        sys.exit()
    provider = get_embedding_provider()
    if provider is None:
        sys.exit("EMBEDDING_PROVIDER is none.")
    with session_factory().begin() as db:
        print(build_embeddings(db, provider))
