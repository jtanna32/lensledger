"""The database connection, shared by the whole app."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

# pool_pre_ping replaces connections that died, e.g. after a PostgreSQL restart.
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Every table class inherits from this."""


def get_db() -> Iterator[Session]:
    """Open a session for one request and close it when the request ends."""
    with SessionLocal() as db:
        yield db


# Routes write `db: DbSession` and FastAPI calls get_db for them.
DbSession = Annotated[Session, Depends(get_db)]
