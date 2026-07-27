from flask import Blueprint, current_app, request

from app.utils.responses import error_response, success_response


devices_blueprint = Blueprint("devices", __name__)


@devices_blueprint.get("/devices")
def list_devices():
    return success_response(current_app.extensions["services"].devices.list_devices())


@devices_blueprint.get("/devices/<device_id>")
def get_device(device_id):
    device = current_app.extensions["services"].devices.get_device(device_id)
    if not device:
        return error_response("找不到指定 Device。", "DEVICE_NOT_FOUND", 404)
    return success_response(device)


@devices_blueprint.patch("/devices/<device_id>")
def update_device(device_id):
    body = request.get_json(silent=True) or {}
    if "enabled" not in body:
        return error_response("缺少 enabled。", "VALIDATION_FAILED", 422)
    device = current_app.extensions["services"].devices.set_enabled(device_id, body["enabled"])
    if not device:
        return error_response("找不到指定 Device。", "DEVICE_NOT_FOUND", 404)
    return success_response(device, "Device 設定已更新。")


@devices_blueprint.post("/devices/<device_id>/actions")
def execute_action(device_id):
    body = request.get_json(silent=True) or {}
    action = body.get("action")
    if not action:
        return error_response("缺少 action。", "VALIDATION_FAILED", 422)
    device, error = current_app.extensions["services"].devices.execute_action(
        device_id,
        action,
        body.get("parameters"),
    )
    if error:
        status = 404 if error["code"] == "DEVICE_NOT_FOUND" else 422
        return error_response(error["message"], error["code"], status)
    return success_response(device, "Action 執行成功。")
