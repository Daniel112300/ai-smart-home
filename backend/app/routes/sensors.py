from flask import Blueprint, current_app, request

from app.utils.responses import error_response, success_response


sensors_blueprint = Blueprint("sensors", __name__)


@sensors_blueprint.get("/sensors")
def list_sensors():
    return success_response(current_app.extensions["services"].sensors.readings())


@sensors_blueprint.post("/sensors/ingest")
def ingest_sensors():
    config = current_app.config
    secret = config["SENSOR_INGEST_SHARED_SECRET"]
    supplied = request.headers.get("X-Sensor-Secret", "")
    if (secret and supplied != secret) or (
        config["APP_ENV"] == "production" and not secret
    ):
        return error_response(
            "Sensor Push 驗證失敗。",
            "SENSOR_AUTH_FAILED",
            401,
        )
    service = current_app.extensions["services"].sensors
    result, error = service.ingest_readings(
        request.get_json(silent=True),
        source="esp32_push",
        idempotency_key=request.headers.get("Idempotency-Key"),
    )
    if result:
        current_app.extensions["services"].automation_engine.process_sensor_update()
    return _sensor_response(result, error, "Sensor readings 已接收。", 202)


@sensors_blueprint.post("/sensors/poll")
def poll_sensors():
    services = current_app.extensions["services"]
    result, error = services.sensors.fetch_from_controller()
    if result:
        services.automation_engine.process_sensor_update()
    return _sensor_response(result, error, "Sensor Controller polling 完成。")


@sensors_blueprint.get("/sensors/latest")
def latest_sensors():
    environment = current_app.extensions["services"].sensors.get_latest_environment_state()
    readings = [
        environment[key]
        for key in ("temperature", "humidity", "presence")
        if environment.get(key)
    ]
    return success_response(readings)


@sensors_blueprint.get("/sensors/<sensor_key>/latest")
def latest_sensor(sensor_key):
    reading = current_app.extensions["services"].sensors.get_latest_reading(sensor_key)
    if not reading:
        return error_response("尚無 Sensor Reading。", "UNKNOWN_SENSOR", 404)
    return success_response(reading)


@sensors_blueprint.get("/sensors/<sensor_key>/history")
def sensor_history(sensor_key):
    filters = _history_filters()
    return success_response(
        current_app.extensions["services"].sensors.get_sensor_history(
            sensor_key,
            filters,
        )
    )


@sensors_blueprint.get("/environment/latest")
def latest_environment():
    return success_response(
        current_app.extensions["services"].sensors.get_latest_environment_state()
    )


@sensors_blueprint.get("/sensor-health")
def sensor_health():
    return success_response(
        current_app.extensions["services"].sensors.get_sensor_health()
    )


@sensors_blueprint.get("/controllers/<controller_id>/status")
def controller_status(controller_id):
    status = current_app.extensions["services"].sensors.get_controller_status(controller_id)
    if not status:
        return error_response(
            "找不到 Sensor Controller。",
            "SENSOR_CONTROLLER_OFFLINE",
            404,
        )
    return success_response(status)


def _history_filters():
    return {
        key: request.args.get(key)
        for key in (
            "capability",
            "quality",
            "source",
            "controller_id",
            "start",
            "end",
        )
        if request.args.get(key)
    }


def _sensor_response(result, error, message, success_status=200):
    if not error:
        return success_response(result, message, success_status)
    statuses = {
        "SENSOR_CONTROLLER_OFFLINE": 503,
        "SENSOR_CONTROLLER_TIMEOUT": 504,
        "SENSOR_CONTROLLER_ERROR": 502,
        "INVALID_SENSOR_PAYLOAD": 422,
        "UNKNOWN_SENSOR": 404,
        "SENSOR_NOT_ACTIVE": 409,
        "DUPLICATE_READING": 409,
        "SENSOR_DATA_STALE": 422,
        "SENSOR_AUTH_FAILED": 401,
        "SENSOR_VALUE_OUT_OF_RANGE": 422,
    }
    return error_response(
        error["message"],
        error["code"],
        statuses.get(error["code"], 400),
    )
