from flask import Blueprint, current_app

from app.utils.responses import success_response


dashboard_blueprint = Blueprint("dashboard", __name__)


@dashboard_blueprint.get("/dashboard")
def dashboard():
    services = current_app.extensions["services"]
    environment = services.sensors.refresh_environment()
    devices = services.device_registry.list_devices(environment=environment)
    history = services.repository.list_control_history(limit=5)
    settings = services.repository.get_settings()
    automation_status = services.automation_engine.get_engine_status()
    recent_automation = services.automations.list_executions()[:5]
    decision = services.decision_engine.current_recommendation()
    budget = services.budget.current()
    schedule = services.schedule_analyzer.analyze()
    weather = services.weather_analyzer.analyze()
    return success_response({
        "sensors": {
            key: environment.get(key)
            for key in ("temperature", "humidity", "presence")
        },
        "environment_status": environment["environment_status"],
        "sensor_source": environment["source"],
        "sensor_last_updated": environment["last_updated"],
        "sensor_gateway": environment.get("gateway"),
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
        "quick_devices": [
            item for item in devices
            if item["device_id"] in {"air_conditioner", "living_room_light"}
            and item.get("controllable")
        ],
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
        "energy": {
            "today_budget": budget["today_budget"],
            "today_remaining": budget["today_remaining"],
            "monthly_budget": budget["monthly_budget"],
            "estimated_month_end": budget["estimated_month_end"],
            "over_budget_risk": budget["over_budget_risk"],
        },
        "calendar": {
            "next_event": schedule.get("next_event"),
            "today_status": schedule.get("today_status"),
            "provider": schedule.get("provider"),
        },
        "weather": {
            "temperature": weather.get("temperature"),
            "feels_like": weather.get("feels_like"),
            "condition": weather.get("weather"),
            "rain_probability": weather.get("rain_probability"),
            "heat_warning": weather.get("heat_warning"),
            "provider": weather.get("provider"),
        },
        "providers": services.provider_status.get(),
    })
