from flask import Flask

from app.config import get_config
from app.errors import register_error_handlers
from app.extensions import api, cors, db, jwt, migrate


def create_app(config_name=None):
    app = Flask(__name__)
    app.config.from_object(get_config(config_name))

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )
    api.init_app(app)

    register_error_handlers(app)
    _register_blueprints(api)

    return app


def _register_blueprints(api):
    from app.api.health import blp as health_blp

    api.register_blueprint(health_blp)
