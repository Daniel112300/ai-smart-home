from flask import Blueprint, current_app

from app.utils.responses import success_response


dashboard_blueprint = Blueprint("dashboard", __name__)


@dashboard_blueprint.get("/dashboard")
def dashboard():
    services = current_app.extensions["services"]
    devices = services.devices.list_devices()
    environment = services.sensors.get_latest_environment_state()
    history = services.repository.list_control_history(limit=5)
    settings = services.repository.get_settings()
    automation_status = services.automation_engine.get_engine_status()
    recent_automation = services.automations.list_executions()[:5]
    decision = services.decision_engine.current_recommendation()
    return success_response({
        "sensors": {
            key: environment.get(key)
            for key in ("temperature", "humidity", "presence")
        },
        "environment_status": environment["environment_status"],
        "sensor_source": environment["source"],
        "sensor_last_updated": environment["last_updated"],
        "air_conditioner": next(
            item for item in devices if item["device_id"] == "air_conditioner"
        ),
        "system_mode": settings.get("system_mode", "auto"),
        "connected_device_count": sum(
            item["connection_status"] == "online" for item in devices
        ),
        "device_count": len(devices),
        "recent_history": history,
        "recent_sensor_readings": services.sensors.get_sensor_history()[:5],
        "quick_devices": devices[:5],
        "automation": {
            "active_count": automation_status["active_rule_count"],
            "engine_status": automation_status["status"],
            "last_evaluation_at": automation_status.get("last_evaluation_at"),
            "recent_executions": recent_automation,
        },
        "decision": {
            "recommendation": decision["recommendation"],
            "confidence": decision["confidence"],
            "explanation": decision["explanation"],
            "comfort_score": decision["analysis"].get("comfort_score"),
            "energy_status": decision["analysis"].get("budget_status"),
            "source": decision["source"],
            "created_at": decision["created_at"],
        },
    })
