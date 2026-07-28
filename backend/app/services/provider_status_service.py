class ProviderStatusService:
    def __init__(self, ai, calendar, weather):
        self.ai = ai
        self.calendar = calendar
        self.weather = weather

    def get(self):
        return {
            "ai": self._status(self.ai),
            "calendar": self._status(self.calendar),
            "weather": self._status(self.weather),
        }

    @staticmethod
    def _status(provider):
        health = provider.health_check()
        mode = health.get("mode") or (
            "mock" if provider.name == "mock" else "real"
        )
        if mode == "mock":
            status = "Mock"
        else:
            status = "Connected" if health.get("connected", health.get("available")) else "Disconnected"
        return {
            "provider": provider.name,
            "mode": mode,
            "status": status,
            "connected": health.get("connected", health.get("available", False)),
        }
