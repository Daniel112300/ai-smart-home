from flask import Blueprint, current_app

from app.utils.responses import success_response


dashboard_blueprint = Blueprint("dashboard", __name__)


@dashboard_blueprint.get("/dashboard")
def dashboard():
    services = current_app.extensions["services"]
    devices = services.devices.list_devices()
    readings = services.sensors.latest()
    history = services.repository.list_control_history(limit=5)
    settings = services.repository.get_settings()
    return success_response({
        "sensors": readings,
        "air_conditioner": next(
            item for item in devices if item["device_id"] == "air_conditioner"
        ),
        "system_mode": settings.get("system_mode", "auto"),
        "connected_device_count": sum(
            item["connection_status"] == "online" for item in devices
        ),
        "device_count": len(devices),
        "recent_history": history,
        "recent_sensor_readings": services.sensors.readings()[:5],
        "quick_devices": devices[:5],
    })
