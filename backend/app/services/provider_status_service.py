class ProviderStatusService:
    def __init__(self, ai, calendar, weather, hardware=None, speech=None):
        self.ai = ai
        self.calendar = calendar
        self.weather = weather
        self.hardware = hardware
        self.speech = speech

    def get(self):
        result = {
            "ai": self._status(self.ai),
            "calendar": self._status(self.calendar),
            "weather": self._status(self.weather),
        }
        if self.hardware:
            result["hardware"] = self._status(self.hardware)
        if self.speech:
            result["speech"] = self._status(self.speech)
        result["wake_word"] = {
            "provider": "esp32", "mode": "push_to_talk",
            "status": "Mock", "connected": True,
        }
        return result

    @staticmethod
    def _status(provider):
        health = provider.health_check()
        mode = health.get("mode") or (
            "mock" if provider.name == "mock" else "real"
        )
        if mode == "mock":
            status = "Mock"
        else:
            status = health.get("status") or (
                "Connected"
                if health.get("connected", health.get("available"))
                else "Disconnected"
            )
        return {
            "provider": provider.name,
            "mode": mode,
            "status": status,
            "connected": health.get("connected", health.get("available", False)),
        }
