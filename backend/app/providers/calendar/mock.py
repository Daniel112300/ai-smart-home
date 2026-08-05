from datetime import datetime

from app.providers.calendar.base import BaseCalendarProvider


class MockCalendarProvider(BaseCalendarProvider):
    name = "mock"

    def today(self):
        today = datetime.now().date().isoformat()
        events = [{
            "title": "專題開發",
            "start_at": f"{today}T14:00:00+08:00",
            "end_at": f"{today}T17:00:00+08:00",
            "all_day": False,
        }]
        return {
            "provider": self.name,
            "mode": "mock",
            "date": today,
            "events": events,
            "next_event": events[0],
            "leave_time": "08:30",
            "return_time": "18:30",
            "busy": False,
            "today_status": "free",
            "home": True,
            "updated_at": datetime.now().astimezone(),
        }

    def upcoming(self, limit=10):
        return self.today()["events"][:limit]

    def health_check(self):
        return {"provider": self.name, "mode": "mock", "connected": True}
