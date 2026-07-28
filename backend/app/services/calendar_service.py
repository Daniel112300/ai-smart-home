from datetime import datetime, timezone

from app.providers.calendar.google import GoogleCalendarProvider


class CalendarConfigurationError(Exception):
    pass


class CalendarService:
    def __init__(self, repository, provider, config):
        self.repository = repository
        self.provider = provider
        self.config = config
        self.oauth_states = set()

    def today(self):
        return self.provider.today()

    def upcoming(self, limit=10):
        return self.provider.upcoming(limit)

    def authorization_url(self):
        self._require_google_config()
        from google_auth_oauthlib.flow import Flow
        flow = self._flow()
        url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
        )
        self.oauth_states.add(state)
        return {"authorization_url": url, "state": state}

    def oauth_callback(self, authorization_response, state):
        if state not in self.oauth_states:
            raise CalendarConfigurationError("Google OAuth state 無效。")
        try:
            flow = self._flow(state)
            flow.fetch_token(authorization_response=authorization_response)
            credentials = flow.credentials
        except Exception as error:
            raise CalendarConfigurationError("Google OAuth 登入失敗。") from error
        self.oauth_states.discard(state)
        self.repository.save_calendar_token({
            "provider": "google",
            "access_token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "token_expiry": credentials.expiry,
            "scopes": list(credentials.scopes or [GoogleCalendarProvider.READONLY_SCOPE]),
            "updated_at": datetime.now(timezone.utc),
        })
        return {"connected": True, "provider": "google"}

    def status(self):
        return self.provider.health_check()

    def _flow(self, state=None):
        from google_auth_oauthlib.flow import Flow
        return Flow.from_client_config(
            {
                "web": {
                    "client_id": self.config["GOOGLE_CALENDAR_CLIENT_ID"],
                    "client_secret": self.config["GOOGLE_CALENDAR_CLIENT_SECRET"],
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.config["GOOGLE_CALENDAR_REDIRECT_URI"]],
                }
            },
            scopes=[GoogleCalendarProvider.READONLY_SCOPE],
            state=state,
            redirect_uri=self.config["GOOGLE_CALENDAR_REDIRECT_URI"],
        )

    def _require_google_config(self):
        if self.provider.name != "google":
            raise CalendarConfigurationError("Calendar Provider 目前不是 google。")
        if not (
            self.config["GOOGLE_CALENDAR_CLIENT_ID"]
            and self.config["GOOGLE_CALENDAR_CLIENT_SECRET"]
        ):
            raise CalendarConfigurationError("Google OAuth 設定不完整。")
