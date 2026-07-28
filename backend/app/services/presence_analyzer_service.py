class PresenceAnalyzerService:
    def __init__(self, sensor_service):
        self.sensors = sensor_service

    def analyze(self):
        environment = self.sensors.get_latest_environment_state()
        item = environment.get("presence")
        present = item.get("value") if item else None
        return {
            "presence": present,
            "state": "home" if present else "away" if present is False else "unknown",
            "idle_minutes": 0 if present else 30 if present is False else None,
            "sleep": False,
            "away": present is False,
            "occupied_duration_minutes": 45 if present else 0,
            "source": "LD2410 Mock" if self.sensors.hardware_mode == "mock" else "LD2410",
            "status": item.get("status") if item else "unknown",
        }
