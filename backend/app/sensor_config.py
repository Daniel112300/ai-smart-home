SENSOR_DEFINITIONS = {
    "temperature_sensor": {
        "metric": "temperature",
        "unit": "celsius",
        "value_type": "numeric",
        "minimum": -10.0,
        "maximum": 60.0,
    },
    "humidity_sensor": {
        "metric": "humidity",
        "unit": "percent",
        "value_type": "numeric",
        "minimum": 0.0,
        "maximum": 100.0,
    },
    "presence_sensor": {
        "metric": "presence",
        "unit": "boolean",
        "value_type": "boolean",
    },
}

SENSOR_QUALITIES = frozenset({"good", "degraded", "invalid", "unknown"})
CORE_SENSOR_KEYS = {
    "temperature": "room_temperature",
    "humidity": "room_humidity",
    "presence": "room_presence",
}
