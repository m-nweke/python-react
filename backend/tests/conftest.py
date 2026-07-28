import pytest

from app import create_app
from app.extensions import db as _db


@pytest.fixture(scope="session")
def app():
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
