from datetime import datetime, timezone
from datetime import timedelta


class AutonomousPolicyService:
    SAFE_ACTIONS = {
        ("home_became_empty", "turn_off"),
        ("budget_risk_changed", "turn_off"),
    }

    def __init__(self, repository):
        self.repository = repository

    def evaluate(self, event, action, context):
        settings = self.repository.get_autonomous_settings()
        if not settings["enabled"]:
            return self._blocked("disabled", settings)
        if context.get("weather", {}).get("stale") or context.get("environment", {}).get("stale"):
            return self._blocked("sensor_stale", settings)
        if any(
            section.get("connected") is False
            for section in (
                context.get("weather", {}), context.get("calendar", {})
            )
        ):
            return self._blocked("provider_unavailable", settings)
        if 0.9 < float(settings["minimum_confidence"]):
            return self._blocked("minimum_confidence", settings)
        if action["device_id"] not in settings["allowed_devices"]:
            return self._blocked("device_not_allowed", settings)
        if action["action"] not in settings["allowed_actions"]:
            return self._blocked("action_not_allowed", settings)
        if self.repository.count_autonomous_actions_today() >= int(
            settings["daily_maximum_actions"]
        ):
            return self._blocked("daily_limit", settings)
        if self._in_cooldown(action, settings):
            return self._blocked("cooldown", settings)
        if self._quiet_hours(settings):
            return self._blocked("quiet_hours", settings)
        if settings["mode"] == "suggest_only":
            return {"execute": False, "blocked_reason": "suggest_only", "settings": settings}
        if settings["mode"] == "safe_auto" and (
            event["event_type"], action["action"]
        ) not in self.SAFE_ACTIONS:
            return self._blocked("safe_auto_policy", settings)
        return {"execute": True, "blocked_reason": None, "settings": settings}

    def _in_cooldown(self, action, settings):
        cutoff = datetime.now(timezone.utc) - timedelta(
            minutes=int(settings["cooldown_minutes"])
        )
        for event in self.repository.list_autonomous_events(100):
            if event.get("status") != "executed" or event.get("action") != action:
                continue
            created = event.get("created_at")
            if isinstance(created, str):
                created = datetime.fromisoformat(created.replace("Z", "+00:00"))
            if created and created.replace(
                tzinfo=created.tzinfo or timezone.utc
            ) >= cutoff:
                return True
        return False

    @staticmethod
    def _blocked(reason, settings):
        return {"execute": False, "blocked_reason": reason, "settings": settings}

    @staticmethod
    def _quiet_hours(settings):
        start = settings.get("quiet_hours_start")
        end = settings.get("quiet_hours_end")
        if not start or not end:
            return False
        now = datetime.now(timezone.utc).time()
        return start <= now <= end if start <= end else now >= start or now <= end
