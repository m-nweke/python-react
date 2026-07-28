from flask import Flask

from app.config import get_config
from app.errors import register_error_handlers
# `api` is aliased: importing the app.api subpackage below binds the name `api`
# on this module, which would otherwise clobber the smorest singleton and break
# every create_app() after the first.
from app.extensions import api as rest_api
from app.extensions import cors, db, jwt, migrate


def create_app(config_name=None):
    app = Flask(__name__)
    app.config.from_object(get_config(config_name))

    # Imported before init_app so autogenerate and create_all see every table.
    # Bound as `models`, not `app.models`, which would shadow the Flask app above.
    from app import models  # noqa: F401

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )
    rest_api.init_app(app)

    register_error_handlers(app)
    _register_blueprints(rest_api)

    return app


def _register_blueprints(rest_api):
    from app.api.health import blp as health_blp

    rest_api.register_blueprint(health_blp)
