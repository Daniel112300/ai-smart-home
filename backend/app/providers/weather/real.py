import json
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import urlopen

from app.providers.weather.base import BaseWeatherProvider


class WeatherProviderUnavailableError(Exception):
    pass


class RealWeatherProvider(BaseWeatherProvider):
    name = "real"
    CONDITIONS = {
        0: "clear", 1: "mainly_clear", 2: "partly_cloudy", 3: "overcast",
        45: "fog", 48: "fog", 51: "drizzle", 53: "drizzle", 55: "drizzle",
        61: "rain", 63: "rain", 65: "heavy_rain", 80: "rain_showers",
        81: "rain_showers", 82: "heavy_rain_showers", 95: "thunderstorm",
    }

    def __init__(self, config, opener=None):
        self.url = config["WEATHER_API_URL"]
        self.latitude = config["WEATHER_LATITUDE"]
        self.longitude = config["WEATHER_LONGITUDE"]
        self.timeout = config["WEATHER_TIMEOUT_SECONDS"]
        self.heat_threshold = config["WEATHER_HEAT_WARNING_CELSIUS"]
        self.opener = opener or urlopen

    def current(self):
        if not self.latitude or not self.longitude:
            raise WeatherProviderUnavailableError("Weather 座標尚未設定。")
        query = urlencode({
            "latitude": self.latitude,
            "longitude": self.longitude,
            "current": (
                "temperature_2m,relative_humidity_2m,apparent_temperature,"
                "weather_code"
            ),
            "hourly": "precipitation_probability",
            "forecast_days": 1,
            "timezone": "auto",
        })
        try:
            with self.opener(f"{self.url}?{query}", timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception as error:
            raise WeatherProviderUnavailableError("Weather Provider 無法連線。") from error
        current = payload.get("current") or {}
        probability = self._rain_probability(payload, current.get("time"))
        feels_like = current.get("apparent_temperature")
        code = current.get("weather_code")
        return {
            "provider": self.name,
            "mode": "real",
            "weather": self.CONDITIONS.get(code, "unknown"),
            "temperature": current.get("temperature_2m"),
            "humidity": current.get("relative_humidity_2m"),
            "feels_like": feels_like,
            "rain_probability": probability,
            "rain": probability >= 50,
            "heat_warning": feels_like is not None and feels_like >= self.heat_threshold,
            "observed_at": current.get("time") or datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }

    def health_check(self):
        configured = bool(self.latitude and self.longitude)
        return {
            "provider": self.name, "mode": "real",
            "connected": configured, "configured": configured,
        }

    @staticmethod
    def _rain_probability(payload, observed_time):
        hourly = payload.get("hourly") or {}
        times = hourly.get("time") or []
        values = hourly.get("precipitation_probability") or []
        if observed_time in times:
            return values[times.index(observed_time)]
        return values[0] if values else 0
