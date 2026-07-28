from app.providers.weather.base import BaseWeatherProvider


class GoogleWeatherProvider(BaseWeatherProvider):
    def current(self):
        raise NotImplementedError("Google Weather Provider 尚未啟用。")
