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


@devices_blueprint.get("/devices/<device_id>/controller-status")
def get_controller_status(device_id):
    result, error = current_app.extensions["services"].devices.controller_status(device_id)
    if error:
        status = 409 if error["code"] in {
            "DEVICE_NOT_ACTIVE", "DEVICE_NOT_CONFIGURED", "DEVICE_READ_ONLY",
        } else 404
        return error_response(error["message"], error["code"], status)
    return success_response(result)


@devices_blueprint.patch("/devices/<device_id>")
def update_device(device_id):
    body = request.get_json(silent=True) or {}
    if "enabled" not in body:
        return error_response("缺少 enabled。", "VALIDATION_FAILED", 422)
    result, error = current_app.extensions["services"].devices.set_enabled(
        device_id,
        body["enabled"],
        body.get("source", "device_page"),
    )
    if error:
        status = 409 if error["code"] in {
            "DEVICE_NOT_ACTIVE", "DEVICE_NOT_CONFIGURED", "DEVICE_READ_ONLY",
        } else 404
        return error_response(error["message"], error["code"], status)
    return success_response(result, "Device 設定已更新。")


@devices_blueprint.post("/devices/<device_id>/enable")
def enable_device(device_id):
    return _set_enabled(device_id, True)


@devices_blueprint.post("/devices/<device_id>/disable")
def disable_device(device_id):
    return _set_enabled(device_id, False)


def _set_enabled(device_id, enabled):
    body = request.get_json(silent=True) or {}
    result, error = current_app.extensions["services"].devices.set_enabled(
        device_id,
        enabled,
        body.get("source", "device_page"),
    )
    if error:
        status = 409 if error["code"] in {
            "DEVICE_NOT_ACTIVE", "DEVICE_NOT_CONFIGURED", "DEVICE_READ_ONLY",
        } else 404
        return error_response(error["message"], error["code"], status)
    message = "Device 啟用成功。" if enabled else "Device 停用成功。"
    return success_response(result, message)


@devices_blueprint.post("/devices/<device_id>/actions")
def execute_action(device_id):
    body = request.get_json(silent=True) or {}
    action = body.get("action")
    if not action:
        return error_response("缺少 action。", "VALIDATION_FAILED", 422)
    device, error = current_app.extensions["services"].devices.execute_action(
        device_id,
        action,
        body.get("source", "device_page"),
        body.get("parameters"),
    )
    if error:
        statuses = {
            "DEVICE_NOT_FOUND": 404,
            "DEVICE_DISABLED": 409,
            "DEVICE_CONTROLLER_OFFLINE": 503,
            "DEVICE_CONTROLLER_TIMEOUT": 504,
            "DEVICE_CONTROLLER_ERROR": 502,
            "DEVICE_NOT_ACTIVE": 409,
            "DEVICE_NOT_CONFIGURED": 409,
            "DEVICE_READ_ONLY": 409,
        }
        status = statuses.get(error["code"], 422)
        return error_response(error["message"], error["code"], status)
    labels = {
        "air_conditioner": "冷氣",
        "living_room_light": "客廳燈",
    }
    action_labels = {"turn_on": "開啟", "turn_off": "關閉"}
    message = (
        f"{labels[device_id]}{action_labels[action]}指令已送出"
        if device["adapter"] == "esp32_http"
        and device_id in labels
        and action in action_labels
        else "設備控制成功。"
    )
    return success_response(device, message)
