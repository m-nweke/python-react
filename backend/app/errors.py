"""A single error envelope for every failure the API can produce.

    {"error": {"code": ..., "message": ..., "details": [...]}}

The frontend gets exactly one error path to handle, and validation failures carry
per-field entries in ``details`` that a form can map onto its inputs.
"""

import logging
import uuid

from marshmallow import ValidationError
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)

# Maps HTTP status to the stable, machine-readable code clients switch on.
STATUS_CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "validation_error",
    429: "rate_limited",
    500: "internal_error",
}


def error_response(status, message, code=None, details=None):
    body = {
        "error": {
            "code": code or STATUS_CODES.get(status, "error"),
            "message": message,
            "details": details or [],
        }
    }
    return body, status


def _flatten(messages, prefix=""):
    """Turn marshmallow's nested error dict into a flat [{field, issue}] list."""
    details = []
    if isinstance(messages, dict):
        for key, value in messages.items():
            field = f"{prefix}.{key}" if prefix else str(key)
            details.extend(_flatten(value, field))
    elif isinstance(messages, list):
        for item in messages:
            if isinstance(item, (dict, list)):
                details.extend(_flatten(item, prefix))
            else:
                details.append({"field": prefix or "_schema", "issue": str(item)})
    else:
        details.append({"field": prefix or "_schema", "issue": str(messages)})
    return details


def register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def handle_marshmallow_error(exc):
        return error_response(
            422, "Request validation failed", details=_flatten(exc.messages)
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc):
        # webargs/flask-smorest attach parsed validation messages here.
        details = []
        data = getattr(exc, "data", None) or {}
        if "messages" in data:
            messages = data["messages"]
            # webargs nests under the request location, e.g. {"json": {...}}.
            if isinstance(messages, dict) and messages.keys() <= {
                "json",
                "query",
                "form",
                "headers",
                "cookies",
                "files",
                "path",
            }:
                for location_messages in messages.values():
                    details.extend(_flatten(location_messages))
            else:
                details.extend(_flatten(messages))

        message = data.get("message") or exc.description
        return error_response(exc.code, message, details=details)

    @app.errorhandler(Exception)
    def handle_unexpected(exc):
        # Log with a correlation id; never leak internals to the client.
        incident = uuid.uuid4().hex[:12]
        logger.exception("Unhandled exception [incident=%s]", incident)
        return error_response(
            500,
            f"An unexpected error occurred (incident {incident})",
        )
