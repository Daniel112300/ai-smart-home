from datetime import datetime, timezone

from app.providers.weather.base import BaseWeatherProvider


class MockWeatherProvider(BaseWeatherProvider):
    name = "mock"

    def current(self):
        return {
            "provider": self.name,
            "mode": "mock",
            "weather": "partly_cloudy",
            "temperature": 31.0,
            "humidity": 72,
            "feels_like": 34.0,
            "rain_probability": 20,
            "rain": False,
            "heat_warning": True,
            "observed_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }

    def health_check(self):
        return {"provider": self.name, "mode": "mock", "connected": True}
