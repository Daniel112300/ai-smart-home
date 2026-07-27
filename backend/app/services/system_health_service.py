class SystemHealthService:
    def __init__(self, repository, use_mock_repository):
        self.repository = repository
        self.use_mock_repository = use_mock_repository

    def status(self):
        database_status = "mock" if self.use_mock_repository else self._database_status()
        return {
            "flask_backend": "online",
            "mysql": database_status,
            "raspberry_pi": "development_host",
            "esp32_s3": "mock",
            "esp_claw": "mock",
            "ai_service": "mock",
            "demo_mode": self.use_mock_repository,
        }

    def _database_status(self):
        try:
            return "online" if self.repository.health_check() else "offline"
        except Exception:
            return "offline"
