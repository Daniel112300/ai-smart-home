from datetime import datetime, timezone
from threading import Lock


class AutonomousAgentService:
    def __init__(
        self, repository, context_builder, detector, policy, devices, config
    ):
        self.repository = repository
        self.context_builder = context_builder
        self.detector = detector
        self.policy = policy
        self.devices = devices
        self.check_interval = config["AUTONOMOUS_CHECK_INTERVAL_SECONDS"]
        self.last_check = None
        self.last_blocked_reason = None
        self.lock = Lock()

    def evaluate(self):
        if not self.lock.acquire(blocking=False):
            self.last_blocked_reason = "execution_locked"
            return []
        try:
            return self._evaluate_locked()
        finally:
            self.lock.release()

    def _evaluate_locked(self):
        context = self.context_builder.build()
        detected = self.detector.detect(context)
        results = []
        existing_keys = {
            item["event_key"] for item in self.repository.list_autonomous_events(200)
        }
        for event in detected:
            if event["event_key"] in existing_keys:
                self.last_blocked_reason = "duplicate_event"
                continue
            action = self._recommend(event, context)
            decision = self.policy.evaluate(event, action, context)
            status = "suggested"
            execution = None
            if decision["execute"]:
                device = self.devices.get_device(action["device_id"])
                if device and device.get("status") == (
                    "on" if action["action"] == "turn_on" else "off"
                ):
                    status = "skipped"
                    decision["blocked_reason"] = "target_state_reached"
                else:
                    execution, error = self.devices.execute_action(
                        action["device_id"], action["action"], "autonomous"
                    )
                    status = "executed" if not error else "failed"
                    if error:
                        decision["blocked_reason"] = error["code"]
            self.last_blocked_reason = decision.get("blocked_reason")
            saved = self.repository.add_autonomous_event({
                "event_key": event["event_key"],
                "event_type": event["event_type"],
                "status": status,
                "context": self._summary(context),
                "recommendation": self._message(event, action),
                "confidence": 0.9,
                "action": action,
                "blocked_reason": decision.get("blocked_reason"),
                "reasoning_summary": self._message(event, action),
            })
            if saved:
                results.append({**saved, "execution": execution})
        self.last_check = datetime.now(timezone.utc)
        return results

    def status(self):
        settings = self.repository.get_autonomous_settings()
        events = self.repository.list_autonomous_events(1)
        return {
            "enabled": settings["enabled"], "mode": settings["mode"],
            "last_event": events[0] if events else None,
            "last_check": self.last_check,
            "next_check_seconds": self.check_interval,
            "daily_action_count": self.repository.count_autonomous_actions_today(),
            "blocked_reason": self.last_blocked_reason,
        }

    @staticmethod
    def _recommend(event, context):
        if event["event_type"] in {
            "temperature_threshold_crossed", "weather_heat_warning",
        }:
            return {"device_id": "air_conditioner", "action": "turn_on"}
        active = next(
            (
                device_id for device_id, device in context.get("devices", {}).items()
                if device.get("state") == "on"
            ),
            "living_room_light",
        )
        return {"device_id": active, "action": "turn_off"}

    @staticmethod
    def _message(event, action):
        return (
            f"{event['event_type']}：建議 {action['action']} "
            f"{action['device_id']}。"
        )

    @staticmethod
    def _summary(context):
        return {
            key: context.get(key) for key in (
                "environment", "weather", "calendar", "budget", "presence",
                "comfort", "current_recommendation",
            )
        }
