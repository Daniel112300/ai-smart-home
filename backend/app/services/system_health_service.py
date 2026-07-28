class SystemHealthService:
    def __init__(
        self, repository, device_service, sensor_service,
        automation_engine, use_mock_repository, provider_status=None,
        autonomous=None, autonomous_scheduler=None, demo_mode=False,
    ):
        self.repository = repository
        self.device_service = device_service
        self.sensor_service = sensor_service
        self.automation_engine = automation_engine
        self.use_mock_repository = use_mock_repository
        self.provider_status = provider_status
        self.autonomous = autonomous
        self.autonomous_scheduler = autonomous_scheduler
        self.demo_mode = demo_mode

    def status(self):
        database = "mock" if self.use_mock_repository else self._database_status()
        providers = self.provider_status.get() if self.provider_status else {}
        sensor_health = self.sensor_service.get_sensor_health()
        unavailable = sum(
            item.get("status") == "Disconnected" for item in providers.values()
        )
        stale = sum(item.get("status") == "stale" for item in sensor_health)
        hardware = providers.get("hardware", {})
        legacy_esp32 = self.device_service.first_esp32_controller_status()
        sensor_controller = self.sensor_service.get_controller_status() or {
            "status": "unknown", "last_seen_at": None,
            "response_time_ms": None, "firmware_version": None,
            "wifi_rssi": None, "free_heap": None,
        }
        overall = "healthy"
        if unavailable or stale:
            overall = "degraded"
        if database == "offline":
            overall = "unavailable"
        return {
            "status": overall,
            "backend": "healthy",
            "database": database,
            "scheduler": self.automation_engine.get_engine_status(),
            "autonomous_scheduler": (
                "running" if self.autonomous_scheduler
                and self.autonomous_scheduler.started else "stopped"
            ),
            "providers": providers,
            "esp32": providers.get("hardware", {}),
            "esp32_controller": {
                "status": legacy_esp32.get("status", "unknown"),
                "last_checked": legacy_esp32.get("last_checked"),
                "response_time_ms": legacy_esp32.get("response_time_ms"),
            },
            "sensor_hub": {
                **sensor_controller,
                "sensor_count": len(sensor_health),
                "stale_sensor_count": stale,
                "invalid_sensor_count": sum(
                    item.get("status") == "invalid" for item in sensor_health
                ),
                "mode": self.sensor_service.hardware_client.mode,
            },
            "sensor_freshness": {
                "stale_count": stale, "total": len(sensor_health),
            },
            "autonomous": self.autonomous.status() if self.autonomous else None,
            "flask_backend": "online",
            "mysql": database,
            "raspberry_pi": "development_host",
            "esp32_s3": legacy_esp32.get("status", "unknown"),
            "automation_engine": self.automation_engine.get_engine_status(),
            "esp_claw": "not_connected",
            "ai_service": providers.get("ai", {}).get("status", "unknown"),
            "demo_mode": self.demo_mode,
        }

    def _database_status(self):
        try:
            return "online" if self.repository.health_check() else "offline"
        except Exception:
            return "offline"
