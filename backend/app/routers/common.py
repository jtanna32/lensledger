"""Small helpers that more than one router uses."""

from typing import Annotated

from fastapi import HTTPException, Path, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

MAX_INT = 2_147_483_647  # the largest value a PostgreSQL integer column can hold
RecordId = Annotated[int, Path(ge=1, le=MAX_INT)]


def commit_or_409(db: Session, unique_rule: str, message: str) -> None:
    """Commit, and turn a broken uniqueness rule into a clear 409 error.

    unique_rule is the name of the unique index or constraint in the database.
    Any other database error is a bug, so it is raised unchanged.
    """
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if error.orig.diag.constraint_name != unique_rule:
            raise
        raise HTTPException(status.HTTP_409_CONFLICT, message) from error
