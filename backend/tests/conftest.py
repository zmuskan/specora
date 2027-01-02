from __future__ import annotations

import os

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://specora:specora@localhost:5432/specora_test"
)
os.environ["RATE_LIMIT_PER_MINUTE"] = "100000"

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import get_engine, session_factory
from app.main import create_app
from app.services.catalogue.sources import DEMO_SOURCE
from app.services.ingestion.catalogue_file import read_catalogue
from app.services.ingestion.pipeline import (
    build_documents,
    build_embeddings,
    import_catalogue,
)
from app.services.retrieval.embeddings import get_embedding_provider
from tests.fixture_catalogue import clean_rows, write


@pytest.fixture(scope="session")
def database(tmp_path_factory):
    """A migrated database holding the made-up fixture catalogue."""
    assert get_engine().url.database.endswith("_test"), "refusing to reset a non-test database"
    with get_engine().begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    command.upgrade(Config("alembic.ini"), "head")
    path = write(tmp_path_factory.mktemp("catalogue") / "fixture.xlsx", clean_rows())
    with session_factory().begin() as session:
        import_catalogue(session, read_catalogue(path), DEMO_SOURCE)
        build_documents(session)
        build_embeddings(session, get_embedding_provider())


@pytest.fixture
def db(database):
    """A session whose changes are rolled back."""
    session = session_factory()()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def settings():
    return get_settings()


@pytest.fixture
def client(database):
    with TestClient(create_app(), raise_server_exceptions=False) as test_client:
        yield test_client
