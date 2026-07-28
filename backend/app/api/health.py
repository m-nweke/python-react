from flask import current_app
from flask.views import MethodView
from flask_smorest import Blueprint
from marshmallow import Schema, fields
from sqlalchemy import text

from app.extensions import db

blp = Blueprint(
    "health", __name__, url_prefix="/api", description="Liveness and readiness"
)


class HealthSchema(Schema):
    status = fields.Str()
    database = fields.Str()


@blp.route("/health")
class Health(MethodView):
    @blp.response(200, HealthSchema)
    def get(self):
        """Liveness check.

        Reports database reachability without failing the check, so the endpoint
        stays usable for diagnosing a DB outage rather than going dark with it.
        """
        try:
            db.session.execute(text("SELECT 1"))
            database = "ok"
        except Exception:
            current_app.logger.warning("Health check could not reach the database")
            database = "unavailable"
        return {"status": "ok", "database": database}
