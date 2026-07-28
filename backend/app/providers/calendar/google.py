from app.providers.calendar.base import BaseCalendarProvider


class GoogleCalendarProvider(BaseCalendarProvider):
    def today(self):
        raise NotImplementedError("Google Calendar Provider 尚未啟用。")
