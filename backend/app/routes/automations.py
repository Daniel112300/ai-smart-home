from flask import Blueprint, current_app, request

from app.utils.responses import error_response, success_response


automations_blueprint = Blueprint("automations", __name__)


def services():
    return current_app.extensions["services"]


def automation_error(error, default_status=422):
    status = 404 if error["code"] == "AUTOMATION_NOT_FOUND" else default_status
    if error["code"] in {
        "AUTOMATION_COOLDOWN_ACTIVE",
        "AUTOMATION_ALREADY_RUNNING",
    }:
        status = 409
    if error["code"] == "AUTOMATION_ENGINE_DISABLED":
        status = 503
    return error_response(error["message"], error["code"], status)


@automations_blueprint.get("/automations")
def list_automations():
    filters = {
        key: request.args.get(key) for key in ("trigger_type",) if request.args.get(key)
    }
    if request.args.get("enabled") is not None:
        filters["enabled"] = request.args.get("enabled").lower() == "true"
    return success_response(services().automations.list_rules(filters))


@automations_blueprint.get("/automations/<int:rule_id>")
def get_automation(rule_id):
    rule = services().automations.get_rule(rule_id)
    if not rule:
        return error_response("找不到 Automation Rule。", "AUTOMATION_NOT_FOUND", 404)
    return success_response(rule)


@automations_blueprint.post("/automations")
def create_automation():
    rule, error = services().automations.create_rule(request.get_json(silent=True) or {})
    if error:
        return automation_error(error)
    return success_response(rule, "Automation Rule 已建立。", 201)


@automations_blueprint.put("/automations/<int:rule_id>")
def update_automation(rule_id):
    rule, error = services().automations.update_rule(
        rule_id, request.get_json(silent=True) or {}
    )
    if error:
        return automation_error(error)
    return success_response(rule, "Automation Rule 已更新。")


@automations_blueprint.delete("/automations/<int:rule_id>")
def delete_automation(rule_id):
    deleted, error = services().automations.delete_rule(rule_id)
    if error:
        return automation_error(error)
    return success_response({"deleted": deleted}, "Automation Rule 已刪除。")


@automations_blueprint.post("/automations/<int:rule_id>/enable")
def enable_automation(rule_id):
    return _set_enabled(rule_id, True)


@automations_blueprint.post("/automations/<int:rule_id>/disable")
def disable_automation(rule_id):
    return _set_enabled(rule_id, False)


@automations_blueprint.patch("/automations/<int:rule_id>/state")
def update_automation_state(rule_id):
    body = request.get_json(silent=True) or {}
    if "enabled" not in body:
        return error_response("缺少 enabled。", "INVALID_AUTOMATION_RULE", 422)
    return _set_enabled(rule_id, bool(body["enabled"]))


def _set_enabled(rule_id, enabled):
    rule, error = services().automations.set_enabled(rule_id, enabled)
    if error:
        return automation_error(error)
    return success_response(rule, "Automation 狀態已更新。")


@automations_blueprint.post("/automations/<int:rule_id>/test")
def test_automation(rule_id):
    result, error = services().automation_engine.test_rule(rule_id)
    if error:
        return automation_error(error)
    return success_response(result, "Automation 測試完成，未執行 Action。")


@automations_blueprint.post("/automations/<int:rule_id>/run")
def run_automation(rule_id):
    result, error = services().automation_engine.run_manual(rule_id)
    if error:
        return automation_error(error)
    return success_response(result, "Automation 手動執行完成。")


@automations_blueprint.get("/automations/<int:rule_id>/history")
def automation_history(rule_id):
    items = services().automations.rule_history(rule_id, dict(request.args))
    if items is None:
        return error_response("找不到 Automation Rule。", "AUTOMATION_NOT_FOUND", 404)
    return success_response(items)


@automations_blueprint.get("/automation-executions")
def automation_executions():
    filters = {
        key: request.args.get(key)
        for key in ("status", "trigger_type", "device_id", "error_code", "start", "end")
        if request.args.get(key)
    }
    if request.args.get("rule_id"):
        filters["rule_id"] = int(request.args["rule_id"])
    return success_response(services().automations.list_executions(filters))


@automations_blueprint.get("/automation-engine/status")
def automation_engine_status():
    return success_response(services().automation_engine.get_engine_status())


@automations_blueprint.post("/automation-engine/evaluate")
def evaluate_automation_engine():
    if current_app.config["APP_ENV"] != "development":
        return error_response("僅開發環境可手動 Evaluate。", "AUTOMATION_ENGINE_DISABLED", 403)
    result = services().automation_engine.evaluate_enabled_rules()
    if result.get("code"):
        return automation_error(result)
    return success_response(result, "Automation Engine Evaluation 完成。")
