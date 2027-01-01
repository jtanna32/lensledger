"""Test for the made-up demo data."""

from app.database import SessionLocal
from app.seed import add_demo_data


def test_demo_data_is_added_only_once(client):
    with SessionLocal() as db:
        assert add_demo_data(db) is True
        assert add_demo_data(db) is False

    for path in ["/customers", "/frames", "/orders"]:
        assert len(client.get(path).json()) == 3
