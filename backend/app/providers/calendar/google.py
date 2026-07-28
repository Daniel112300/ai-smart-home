from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.providers.calendar.base import BaseCalendarProvider


class CalendarProviderUnavailableError(Exception):
    pass


class GoogleCalendarProvider(BaseCalendarProvider):
    name = "google"
    READONLY_SCOPE = "https://www.googleapis.com/auth/calendar.readonly"

    def __init__(
        self, repository, config, timezone_name="Asia/Taipei", service_builder=None
    ):
        self.repository = repository
        self.config = config
        self.timezone = ZoneInfo(timezone_name)
        self.service_builder = service_builder

    def today(self):
        now = datetime.now(self.timezone)
        start = datetime.combine(now.date(), time.min, self.timezone)
        end = start + timedelta(days=1)
        events = self._list(start, end, 50)
        return {
            "provider": self.name,
            "mode": "real",
            "date": now.date().isoformat(),
            "events": events,
            "next_event": next(
                (event for event in events if event["end_at"] > now.isoformat()), None
            ),
            "leave_time": self._boundary(events, ("leave", "出門", "離家")),
            "return_time": self._boundary(events, ("return", "回家")),
            "busy": len(events) >= 3,
            "today_status": "busy" if len(events) >= 3 else "free",
            "updated_at": datetime.now(timezone.utc),
        }

    def upcoming(self, limit=10):
        now = datetime.now(self.timezone)
        return self._list(now, now + timedelta(days=30), limit)

    def health_check(self):
        token = self.repository.get_calendar_token("google")
        return {
            "provider": self.name,
            "mode": "real",
            "connected": bool(token and token.get("refresh_token")),
        }

    def _list(self, start, end, limit):
        service = self._service()
        result = service.events().list(
            calendarId="primary",
            timeMin=start.astimezone(timezone.utc).isoformat(),
            timeMax=end.astimezone(timezone.utc).isoformat(),
            maxResults=limit,
            singleEvents=True,
            orderBy="startTime",
        ).execute()
        return [self._event(item) for item in result.get("items", [])]

    def _service(self):
        token = self.repository.get_calendar_token("google")
        if not token:
            raise CalendarProviderUnavailableError("Google Calendar 尚未連線。")
        if self.service_builder:
            return self.service_builder(token)
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        credentials = Credentials(
            token=token.get("access_token"),
            refresh_token=token.get("refresh_token"),
            token_uri="https://oauth2.googleapis.com/token",
            client_id=self.config["GOOGLE_CALENDAR_CLIENT_ID"],
            client_secret=self.config["GOOGLE_CALENDAR_CLIENT_SECRET"],
            scopes=[self.READONLY_SCOPE],
            expiry=token.get("token_expiry"),
        )
        return build("calendar", "v3", credentials=credentials, cache_discovery=False)

    def _event(self, item):
        start = item.get("start", {})
        end = item.get("end", {})
        return {
            "title": item.get("summary") or "未命名行程",
            "start_at": start.get("dateTime") or start.get("date"),
            "end_at": end.get("dateTime") or end.get("date"),
            "all_day": "date" in start,
        }

    @staticmethod
    def _boundary(events, keywords):
        for event in events:
            if any(word.lower() in event["title"].lower() for word in keywords):
                return event["start_at"]
        return None
