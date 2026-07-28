import os

import pytest
from sqlalchemy import create_engine, text

from app import create_app
from app.extensions import db as _db

OWNER_URL = os.getenv(
    "MIGRATION_TEST_DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/ledger_test",
)


@pytest.fixture(scope="session", autouse=True)
def clean_schema():
    """Start every run from an empty schema owned by app_user.

    A previous run that died mid-test can leave behind tables owned by postgres,
    which app_user then cannot drop -- every subsequent run fails on teardown
    until someone resets the database by hand.
    """
    engine = create_engine(OWNER_URL)
    try:
        with engine.begin() as connection:
            connection.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            connection.execute(text("CREATE SCHEMA public"))
            connection.execute(
                text("GRANT USAGE, CREATE ON SCHEMA public TO app_user")
            )
    except Exception as exc:  # pragma: no cover - environment problem, not a test
        pytest.exit(f"Cannot reach the test database at {OWNER_URL}: {exc}")
    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def app(clean_schema):
    app = create_app("test")
    with app.app_context():
        yield app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    """A clean schema per test.

    Phase 2 adds models; until then this only exercises connectivity. Tables are
    dropped and recreated rather than truncated so that migrations-vs-models drift
    surfaces as a test failure.
    """
    _db.create_all()
    yield _db
    _db.session.rollback()
    _db.drop_all()
