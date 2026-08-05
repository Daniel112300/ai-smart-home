from flask import Blueprint, current_app, request

from app.utils.responses import error_response, success_response


autonomous_blueprint = Blueprint("autonomous", __name__)


def services():
    return current_app.extensions["services"]


@autonomous_blueprint.get("/autonomous/status")
def status():
    return success_response(services().autonomous.status())


@autonomous_blueprint.get("/autonomous/settings")
def settings():
    return success_response(services().repository.get_autonomous_settings())


@autonomous_blueprint.put("/autonomous/settings")
def update_settings():
    body = request.get_json(silent=True) or {}
    allowed_modes = {"suggest_only", "safe_auto", "full_auto"}
    if body.get("mode", "suggest_only") not in allowed_modes:
        return error_response("Autonomous mode 無效。", "INVALID_AUTONOMOUS_SETTINGS", 422)
    forbidden_actions = set(body.get("allowed_actions", [])) - {"turn_on", "turn_off"}
    if forbidden_actions:
        return error_response("Allowed Actions 無效。", "INVALID_AUTONOMOUS_SETTINGS", 422)
    return success_response(services().repository.update_autonomous_settings(body))


@autonomous_blueprint.post("/autonomous/evaluate")
def evaluate():
    return success_response(services().autonomous.evaluate())


@autonomous_blueprint.get("/autonomous/events")
def events():
    limit = min(max(int(request.args.get("limit", 100)), 1), 200)
    return success_response(services().repository.list_autonomous_events(limit))
