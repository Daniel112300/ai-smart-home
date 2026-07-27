class SystemHealthService:
    def __init__(self, repository, device_service, use_mock_repository):
        self.repository = repository
        self.device_service = device_service
        self.use_mock_repository = use_mock_repository

    def status(self):
        database_status = "mock" if self.use_mock_repository else self._database_status()
        esp32_status = self.device_service.first_esp32_controller_status()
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
            "esp_claw": "not_connected",
            "ai_service": "mock",
            "demo_mode": self.use_mock_repository,
        }

    def _database_status(self):
        try:
            return "online" if self.repository.health_check() else "offline"
        except Exception:
            return "offline"
