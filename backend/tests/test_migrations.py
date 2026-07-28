"""Migration-level tests.

These run as the schema owner rather than app_user, mirroring how migrations are
applied in every environment.
"""

import os

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from flask_migrate import downgrade, upgrade
from sqlalchemy import create_engine, text

from app import create_app
from app.extensions import db as _db

OWNER_URL = os.getenv(
    "MIGRATION_TEST_DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/ledger_test",
)


def _owner_engine():
    engine = create_engine(OWNER_URL)
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        pytest.skip(f"Schema owner not reachable at {OWNER_URL}")
    return engine


def _reset_schema(engine):
    """Drop everything and hand the schema back to app_user.

    Migrations create tables owned by postgres, which app_user cannot drop. Without
    this reset the model tests -- which create and drop their own tables as
    app_user -- fail with "must be owner of table transactions".
    """
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
        connection.execute(text("GRANT USAGE, CREATE ON SCHEMA public TO app_user"))
        connection.execute(
            text(
                "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
                "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO app_user"
            )
        )


@pytest.fixture
def migration_app(monkeypatch):
    """An app whose migrations target the test database as its owner."""
    monkeypatch.setenv("MIGRATION_DATABASE_URL", OWNER_URL)
    engine = _owner_engine()
    _reset_schema(engine)

    app = create_app("test")
    with app.app_context():
        try:
            yield app
        finally:
            _db.session.remove()
            _db.engine.dispose()
            _reset_schema(engine)


def test_migration_round_trips_twice(migration_app):
    """Downgrade must leave nothing behind -- including the user_role enum type.

    Autogenerate creates enum types implicitly but never drops them, so a
    downgrade that looks clean still fails the next upgrade with
    "type user_role already exists".
    """
    engine = _owner_engine()

    for cycle in range(2):
        upgrade()
        with engine.connect() as connection:
            tables = set(
                connection.execute(
                    text(
                        "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
                    )
                ).scalars()
            )
        assert {"tenants", "users", "transactions"} <= tables, f"cycle {cycle}"

        downgrade(revision="base")
        with engine.connect() as connection:
            leftover_tables = set(
                connection.execute(
                    text(
                        "SELECT tablename FROM pg_tables WHERE schemaname = 'public' "
                        "AND tablename <> 'alembic_version'"
                    )
                ).scalars()
            )
            leftover_types = connection.execute(
                text("SELECT count(*) FROM pg_type WHERE typname = 'user_role'")
            ).scalar()

        assert leftover_tables == set(), f"tables survived downgrade in cycle {cycle}"
        assert leftover_types == 0, f"enum survived downgrade in cycle {cycle}"


def test_models_and_migrations_agree(migration_app):
    """A model edited without a matching migration fails here, not in production."""
    upgrade()
    engine = _owner_engine()

    with engine.connect() as connection:
        context = MigrationContext.configure(connection)
        diff = compare_metadata(context, _db.metadata)

    # Indexes on expression/ordering can report spurious diffs; ignore nothing
    # for now and surface the raw diff, which is what a developer needs to see.
    assert diff == [], f"models drifted from migrations: {diff}"
