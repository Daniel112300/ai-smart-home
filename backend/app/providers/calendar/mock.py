from datetime import datetime

from app.providers.calendar.base import BaseCalendarProvider


class MockCalendarProvider(BaseCalendarProvider):
    name = "mock"

    def today(self):
        today = datetime.now().date().isoformat()
        return {
            "provider": self.name,
            "date": today,
            "events": [
                {"title": "畢業專題開發", "start": "14:00", "end": "17:00"},
            ],
            "leave_time": "08:30",
            "return_time": "18:30",
            "busy": False,
            "home": True,
        }
