from flask import Blueprint, current_app, request

from app.utils.responses import error_response, success_response


automations_blueprint = Blueprint("automations", __name__)


@automations_blueprint.get("/automations")
def list_automations():
    return success_response(current_app.extensions["services"].automations.list_rules())


@automations_blueprint.patch("/automations/<int:automation_id>/state")
def update_automation_state(automation_id):
    body = request.get_json(silent=True) or {}
    if "enabled" not in body:
        return error_response("缺少 enabled。", "VALIDATION_FAILED", 422)
    rule = current_app.extensions["services"].automations.set_enabled(
        automation_id,
        body["enabled"],
    )
    if not rule:
        return error_response("找不到指定 Automation。", "RESOURCE_NOT_FOUND", 404)
    return success_response(rule, "Automation 狀態已更新。")
