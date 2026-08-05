from flask import Blueprint, current_app, request

from app.utils.responses import error_response, success_response


registry_blueprint = Blueprint("registry", __name__)


@registry_blueprint.get("/ports")
def list_ports():
    filters = {
        key: request.args.get(key)
        for key in ("status", "device_type", "capability")
        if request.args.get(key)
    }
    ports = current_app.extensions["services"].repository.list_ports(filters)
    return success_response([_public_port(port) for port in ports])


@registry_blueprint.get("/ports/<port_key>")
def get_port(port_key):
    port = current_app.extensions["services"].repository.get_port(port_key)
    if not port:
        return error_response("找不到指定 Port。", "PORT_NOT_FOUND", 404)
    return success_response(_public_port(port))


@registry_blueprint.get("/device-registry")
def list_registry():
    filters = {
        key: request.args.get(key)
        for key in ("status", "type", "capability", "search")
        if request.args.get(key)
    }
    services = current_app.extensions["services"]
    environment = services.sensors.refresh_environment()
    return success_response(
        services.device_registry.list_devices(filters, environment=environment)
    )


@registry_blueprint.post("/device-provisioning/drafts")
def create_draft():
    result, error = current_app.extensions["services"].provisioning.create_draft_device(
        request.get_json(silent=True) or {}
    )
    return _response(result, error, "Device draft 已建立。", 201)


@registry_blueprint.post("/device-provisioning/<device_id>/test")
def test_device(device_id):
    result, error = current_app.extensions["services"].provisioning.test_device_connection(
        device_id,
        request.get_json(silent=True) or {},
    )
    return _response(result, error, "Mock Device 測試成功。")


@registry_blueprint.post("/device-provisioning/<device_id>/activate")
def activate_device(device_id):
    result, error = current_app.extensions["services"].provisioning.activate_device(device_id)
    return _response(result, error, "Device 已加入 Fixed Control Channel。")


@registry_blueprint.post("/device-provisioning/<device_id>/cancel")
def cancel_device(device_id):
    result, error = current_app.extensions["services"].provisioning.cancel_provisioning(device_id)
    return _response(result, error, "Device provisioning 已取消。")


@registry_blueprint.get("/device-provisioning/<device_id>")
def provisioning_progress(device_id):
    result = current_app.extensions["services"].provisioning.get_progress(device_id)
    if not result:
        return error_response("找不到指定 Device。", "DEVICE_NOT_FOUND", 404)
    return success_response(result)


@registry_blueprint.get("/device-provisioning/<device_id>/history")
def provisioning_history(device_id):
    provisioning = current_app.extensions["services"].provisioning
    if not provisioning.get_progress(device_id):
        return error_response("找不到指定 Device。", "DEVICE_NOT_FOUND", 404)
    return success_response(provisioning.get_history(device_id))


def _response(result, error, message, success_status=200):
    if not error:
        return success_response(result, message, success_status)
    statuses = {
        "PORT_NOT_FOUND": 404,
        "DEVICE_NOT_FOUND": 404,
        "PORT_NOT_AVAILABLE": 409,
        "GPIO_CONFLICT": 409,
        "PROVISIONING_CONFLICT": 409,
        "PORT_NOT_COMPATIBLE": 422,
        "RESERVED_GPIO": 422,
        "INVALID_DEVICE_TYPE": 422,
        "INVALID_CAPABILITY": 422,
        "DEVICE_NOT_IN_DRAFT": 409,
        "DEVICE_TEST_FAILED": 422,
        "ESP_CLAW_UNAVAILABLE": 503,
        "VALIDATION_FAILED": 400,
    }
    return error_response(error["message"], error["code"], statuses.get(error["code"], 400))


def _public_port(port):
    internal_fields = {
        "gpio_number",
        "secondary_gpio_number",
        "metadata",
    }
    return {
        key: value for key, value in port.items()
        if key not in internal_fields
    }
