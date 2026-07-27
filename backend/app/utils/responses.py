from datetime import date, datetime, timezone
from decimal import Decimal

from flask import jsonify


def serialize_value(value):
    if isinstance(value, datetime):
        timestamp = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
        return timestamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {key: serialize_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [serialize_value(item) for item in value]
    return value


def success_response(data=None, message="", status=200):
    return jsonify({
        "success": True,
        "data": serialize_value(data),
        "message": message,
        "error": None,
    }), status


def error_response(message, code, status=400, details=None):
    error = {"code": code}
    if details:
        error["details"] = serialize_value(details)
    return jsonify({
        "success": False,
        "data": None,
        "message": message,
        "error": error,
    }), status
