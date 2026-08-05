from flask import Blueprint, current_app

from app.providers.hardware.base import HardwareProviderError
from app.utils.responses import error_response, success_response


hardware_blueprint = Blueprint("hardware", __name__)


@hardware_blueprint.get("/hardware/status")
def hardware_status():
    hardware = current_app.extensions["services"].hardware_provider
    try:
        return success_response({
            "health": hardware.health_check(),
            "status": hardware.get_status(),
        })
    except HardwareProviderError as error:
        return error_response(error.message, error.code, 503)


@hardware_blueprint.get("/hardware/sensors")
def hardware_sensors():
    try:
        return success_response(
            current_app.extensions["services"].hardware_provider.get_sensors()
        )
    except HardwareProviderError as error:
        return error_response(error.message, error.code, 503)


@hardware_blueprint.post("/hardware/sync")
def hardware_sync():
    result, error = current_app.extensions["services"].hardware_sensor_sync.sync()
    if error:
        return error_response(error["message"], error["code"], 503)
    return success_response(result, "Hardware sensors 已同步。")
