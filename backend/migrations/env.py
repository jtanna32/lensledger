"""Alembic runs this file each time you use an `alembic` command."""

from alembic import context

from app import models  # noqa: F401  (loads the tables into Base.metadata)
from app.database import Base, engine

if context.is_offline_mode():
    # `alembic upgrade head --sql` prints the SQL instead of running it.
    context.configure(url=engine.url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
