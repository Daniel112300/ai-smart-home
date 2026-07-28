from datetime import datetime, timezone

from app.providers.weather.base import BaseWeatherProvider


class MockWeatherProvider(BaseWeatherProvider):
    name = "mock"

    def current(self):
        return {
            "provider": self.name,
            "weather": "partly_cloudy",
            "temperature": 31.0,
            "humidity": 72,
            "rain": False,
            "heat_warning": True,
            "observed_at": datetime.now(timezone.utc),
        }
