from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.ai_exceptions import ActionExpiredError, ToolExecutionError


def utc_now():
    return datetime.now(timezone.utc)


class ConfirmationService:
    def __init__(self, repository, tool_registry, expiry_seconds=600):
        self.repository = repository
        self.tool_registry = tool_registry
        self.expiry_seconds = expiry_seconds

    def create(self, session_id, response_id, tool_call):
        now = utc_now()
        return self.repository.create_pending_action({
            "action_id": uuid4().hex,
            "session_id": session_id,
            "message_id": None,
            "response_id": response_id,
            "tool_call_id": tool_call["call_id"],
            "tool_name": tool_call["name"],
            "arguments": tool_call["arguments"],
            "status": "pending",
            "expires_at": now + timedelta(seconds=self.expiry_seconds),
            "idempotency_key": f"{session_id}:{tool_call['call_id']}",
        })

    def confirm(self, action_id):
        action = self.repository.get_pending_action(action_id)
        if not action:
            return None
        if action["status"] == "succeeded":
            return action
        if action["status"] != "pending":
            return action
        expires_at = action["expires_at"]
        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= utc_now():
            self.repository.update_pending_action(action_id, {"status": "expired"})
            raise ActionExpiredError("此 Action 已過期。")
        self.repository.update_pending_action(action_id, {
            "status": "executing", "confirmed_at": utc_now(),
        })
        try:
            output = self.tool_registry.execute_side_effect(
                action["tool_name"], action["arguments"]
            )
            if output.get("error"):
                raise ToolExecutionError(output["error"]["message"])
            return self.repository.update_pending_action(action_id, {
                "status": "succeeded", "result": output,
                "executed_at": utc_now(),
            })
        except Exception as error:
            self.repository.update_pending_action(action_id, {
                "status": "failed", "error_code": type(error).__name__,
                "executed_at": utc_now(),
            })
            raise

    def reject(self, action_id):
        action = self.repository.get_pending_action(action_id)
        if not action:
            return None
        if action["status"] == "pending":
            action = self.repository.update_pending_action(action_id, {
                "status": "rejected", "rejected_at": utc_now(),
            })
        return action

    def pending(self, session_id=None):
        return self.repository.list_pending_actions(session_id)
