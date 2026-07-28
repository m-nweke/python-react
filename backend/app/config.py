import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


class BaseConfig:
    """Settings shared by every environment."""

    # --- flask-smorest / OpenAPI ---
    API_TITLE = "Multi-Tenant Ledger API"
    API_VERSION = "v1"
    OPENAPI_VERSION = "3.0.3"
    OPENAPI_URL_PREFIX = "/api"
    OPENAPI_SWAGGER_UI_PATH = "/docs"
    OPENAPI_SWAGGER_UI_URL = "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"
    # Blueprints are registered explicitly, so an unregistered one is a bug, not a warning.
    API_SPEC_OPTIONS = {
        "info": {
            "description": (
                "Multi-tenant transaction ledger. Every tenant-scoped resource is "
                "isolated at the query layer and by Postgres row-level security."
            )
        }
    }

    # --- SQLAlchemy ---
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- JWT ---
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=14)

    # --- CORS ---
    CORS_ORIGINS = ["http://localhost:5173"]

    PROPAGATE_EXCEPTIONS = True


class DevConfig(BaseConfig):
    DEBUG = True
    # Defaults match docker-compose.yml so a fresh clone starts without a .env.
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "postgresql://app_user:app_password@localhost:5432/ledger"
    )
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-not-for-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret-not-for-production")


class TestConfig(BaseConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "TEST_DATABASE_URL",
        "postgresql://app_user:app_password@localhost:5432/ledger_test",
    )
    SECRET_KEY = "test-secret"
    JWT_SECRET_KEY = "test-jwt-secret"


class ProdConfig(BaseConfig):
    DEBUG = False

    def __init__(self):
        # Fail at startup rather than at first request if secrets are missing.
        self.SQLALCHEMY_DATABASE_URI = _require("DATABASE_URL")
        self.SECRET_KEY = _require("SECRET_KEY")
        self.JWT_SECRET_KEY = _require("JWT_SECRET_KEY")
        origins = os.getenv("CORS_ORIGINS")
        if origins:
            self.CORS_ORIGINS = [o.strip() for o in origins.split(",")]


def _require(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} must be set in production")
    return value


CONFIGS = {"dev": DevConfig, "test": TestConfig, "prod": ProdConfig}


def get_config(name=None):
    name = name or os.getenv("FLASK_CONFIG", "dev")
    try:
        config = CONFIGS[name]
    except KeyError:
        raise RuntimeError(
            f"Unknown config {name!r}; expected one of {sorted(CONFIGS)}"
        ) from None
    # ProdConfig validates in __init__, so it must be instantiated.
    return config() if config is ProdConfig else config
