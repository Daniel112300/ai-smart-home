class SystemHealthService:
    def __init__(
        self, repository, device_service, sensor_service,
        automation_engine, use_mock_repository,
    ):
        self.repository = repository
        self.device_service = device_service
        self.sensor_service = sensor_service
        self.automation_engine = automation_engine
        self.use_mock_repository = use_mock_repository

    def status(self):
        database_status = "mock" if self.use_mock_repository else self._database_status()
        esp32_status = self.device_service.first_esp32_controller_status()
        sensor_health = self.sensor_service.get_sensor_health()
        sensor_controller = self.sensor_service.get_controller_status() or {
            "status": "unknown",
            "last_seen_at": None,
            "response_time_ms": None,
            "firmware_version": None,
            "wifi_rssi": None,
            "free_heap": None,
        }
        return {
            "flask_backend": "online",
            "mysql": database_status,
            "raspberry_pi": "development_host",
            "esp32_s3": esp32_status["status"],
            "esp32_controller": {
                "status": esp32_status["status"],
                "last_checked": esp32_status.get("last_checked"),
                "response_time_ms": esp32_status.get("response_time_ms"),
            },
            "sensor_hub": {
                **sensor_controller,
                "sensor_count": len(sensor_health),
                "stale_sensor_count": sum(
                    item["status"] == "stale" for item in sensor_health
                ),
                "invalid_sensor_count": sum(
                    item["status"] == "invalid" for item in sensor_health
                ),
                "mode": self.sensor_service.hardware_client.mode,
            },
            "automation_engine": self.automation_engine.get_engine_status(),
            "esp_claw": "not_connected",
            "ai_service": "mock",
            "demo_mode": self.use_mock_repository,
        }

    def _database_status(self):
        try:
            return "online" if self.repository.health_check() else "offline"
        except Exception:
            return "offline"
