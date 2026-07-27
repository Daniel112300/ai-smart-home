from flask import jsonify


def success_response(data=None, message="", status=200):
    return jsonify({
        "success": True,
        "data": data,
        "message": message,
        "error": None,
    }), status


def error_response(message, code, status=400, details=None):
    error = {"code": code}
    if details:
        error["details"] = details
    return jsonify({
        "success": False,
        "data": None,
        "message": message,
        "error": error,
    }), status
