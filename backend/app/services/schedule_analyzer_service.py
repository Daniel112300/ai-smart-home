from datetime import datetime, timezone


class ScheduleAnalyzerService:
    def __init__(self, repository, provider):
        self.repository = repository
        self.provider = provider

    def analyze(self):
        try:
            schedule = self.provider.today()
        except Exception:
            schedule = {
                "provider": self.provider.name,
                "mode": "real" if self.provider.name != "mock" else "mock",
                "connected": False,
                "date": datetime.now(timezone.utc).date().isoformat(),
                "events": [],
                "next_event": None,
                "busy": None,
                "today_status": "unknown",
                "stale": True,
                "updated_at": datetime.now(timezone.utc),
            }
        self.repository.cache_schedule(schedule)
        return schedule
