import hashlib
from datetime import datetime, timezone


class AutonomousEventDetector:
    def detect(self, context):
        events = []
        environment = context.get("environment") or {}
        presence = context.get("presence") or {}
        weather = context.get("weather") or {}
        budget = context.get("budget") or {}
        temperature = environment.get("indoor_temperature")
        humidity = environment.get("indoor_humidity")
        if temperature is not None and temperature >= 30:
            events.append(("temperature_threshold_crossed", {"value": temperature}))
        if humidity is not None and humidity >= 75:
            events.append(("humidity_threshold_crossed", {"value": humidity}))
        if presence.get("away"):
            events.append(("home_became_empty", {}))
        if weather.get("heat_warning"):
            events.append(("weather_heat_warning", {}))
        if budget.get("over_budget_risk"):
            events.append(("budget_risk_changed", {}))
        if environment.get("stale") or weather.get("stale"):
            events.append(("sensor_became_stale", {}))
        return [
            {
                "event_type": event_type,
                "event_key": self._key(event_type, data),
                "data": data,
            }
            for event_type, data in events
        ]

    @staticmethod
    def _key(event_type, data):
        # A continuously active condition is one timeline event per day.
        bucket = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        raw = f"{event_type}:{bucket}"
        return hashlib.sha256(raw.encode()).hexdigest()
