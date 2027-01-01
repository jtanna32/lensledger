"""Shared test setup. Tests use a separate, real PostgreSQL database."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import make_url, text

from app.config import settings

# The tests empty the tables, so refuse to run on anything but a test database.
if not (make_url(settings.test_database_url).database or "").endswith("_test"):
    raise RuntimeError("TEST_DATABASE_URL must name a database ending in _test")

# This has to happen before app.database is imported, as that creates the engine.
settings.database_url = settings.test_database_url

from app.database import engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    """Build the tables with the real migrations, once per test run."""
    config = Config(Path(__file__).parents[1] / "alembic.ini")
    command.upgrade(config, "head")


@pytest.fixture
def client():
    """Give each test an API client and empty tables."""
    with engine.begin() as connection:
        connection.execute(
            text("TRUNCATE customers, frames, orders RESTART IDENTITY CASCADE")
        )
    with TestClient(app) as test_client:
        yield test_client
