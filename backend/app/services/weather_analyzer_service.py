from datetime import datetime, timezone


class WeatherAnalyzerService:
    def __init__(self, repository, provider):
        self.repository = repository
        self.provider = provider

    def analyze(self):
        try:
            weather = self.provider.current()
        except Exception:
            weather = {
                "provider": self.provider.name,
                "mode": "real" if self.provider.name != "mock" else "mock",
                "connected": False,
                "weather": "unknown",
                "temperature": None,
                "humidity": None,
                "feels_like": None,
                "rain_probability": None,
                "heat_warning": None,
                "observed_at": datetime.now(timezone.utc),
                "stale": True,
            }
        self.repository.cache_weather(weather)
        return weather
