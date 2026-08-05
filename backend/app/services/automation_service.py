from app.services.condition_evaluator import ConditionEvaluationError


class AutomationService:
    TRIGGERS = {"sensor_change", "schedule", "interval", "manual"}
    LOGIC = {"all", "any"}
    ACTIONS = {"turn_on", "turn_off", "enable", "disable"}

    def __init__(self, repository, evaluator, default_cooldown=300):
        self.repository = repository
        self.evaluator = evaluator
        self.default_cooldown = default_cooldown
        self.engine = None

    def bind_engine(self, engine):
        self.engine = engine

    def list_rules(self, filters=None):
        return self.repository.list_automation_rules(filters or {})

    def get_rule(self, rule_id):
        return self.repository.get_automation_rule(rule_id)

    def create_rule(self, payload):
        normalized, error = self._validate(payload)
        if error:
            return None, error
        return self.repository.create_automation_rule(normalized), None

    def update_rule(self, rule_id, payload):
        existing = self.get_rule(rule_id)
        if not existing:
            return None, self._error("AUTOMATION_NOT_FOUND", "找不到 Automation Rule。")
        normalized, error = self._validate({**existing, **payload})
        if error:
            return None, error
        return self.repository.update_automation_rule(rule_id, normalized), None

    def delete_rule(self, rule_id):
        if not self.get_rule(rule_id):
            return False, self._error("AUTOMATION_NOT_FOUND", "找不到 Automation Rule。")
        return self.repository.delete_automation_rule(rule_id), None

    def set_enabled(self, rule_id, enabled):
        rule = self.repository.set_automation_enabled(rule_id, bool(enabled))
        if not rule:
            return None, self._error("AUTOMATION_NOT_FOUND", "找不到 Automation Rule。")
        return rule, None

    def list_executions(self, filters=None):
        return self.repository.list_automation_executions(filters or {})

    def rule_history(self, rule_id, filters=None):
        if not self.get_rule(rule_id):
            return None
        return self.repository.list_automation_executions({
            **(filters or {}), "rule_id": rule_id,
        })

    # Stable structured-data boundary reserved for the future AI Agent.
    def list_rules_for_agent(self):
        return self.list_rules()

    def create_rule_from_structured_data(self, data):
        return self.create_rule(data)

    def update_rule_from_structured_data(self, rule_id, data):
        return self.update_rule(rule_id, data)

    def enable_rule(self, rule_id):
        return self.set_enabled(rule_id, True)

    def disable_rule(self, rule_id):
        return self.set_enabled(rule_id, False)

    def test_rule(self, rule_id):
        return self.engine.test_rule(rule_id) if self.engine else (
            None, self._error("AUTOMATION_ENGINE_DISABLED", "Automation Engine 尚未綁定。")
        )

    def run_rule(self, rule_id):
        return self.engine.run_manual(rule_id) if self.engine else (
            None, self._error("AUTOMATION_ENGINE_DISABLED", "Automation Engine 尚未綁定。")
        )

    def explain_rule(self, rule_id):
        rule = self.get_rule(rule_id)
        if not rule:
            return None
        return {
            "name": rule["name"],
            "trigger_type": rule["trigger_type"],
            "condition_logic": rule["condition_logic"],
            "conditions": rule["conditions_json"],
            "actions": rule["actions_json"],
        }

    def _validate(self, payload):
        required = {"name", "trigger_type", "conditions_json", "actions_json"}
        if not required <= payload.keys():
            return None, self._error(
                "INVALID_AUTOMATION_RULE", "缺少必要 Automation Rule 欄位。"
            )
        if payload["trigger_type"] not in self.TRIGGERS:
            return None, self._error("INVALID_AUTOMATION_RULE", "Trigger Type 不支援。")
        logic = payload.get("condition_logic", "all")
        if logic not in self.LOGIC:
            return None, self._error("INVALID_AUTOMATION_RULE", "Condition Logic 不支援。")
        conditions = payload["conditions_json"]
        actions = payload["actions_json"]
        if not isinstance(conditions, list) or not conditions:
            return None, self._error("INVALID_CONDITION", "至少需要一個 Condition。")
        if not isinstance(actions, list) or not actions:
            return None, self._error("INVALID_ACTION", "至少需要一個 Action。")
        try:
            for condition in conditions:
                self.evaluator.validate(condition)
        except ConditionEvaluationError as error:
            return None, self._error("INVALID_CONDITION", str(error))
        for action in actions:
            if (
                not isinstance(action, dict)
                or action.get("type") != "device_control"
                or not action.get("device_key")
                or action.get("action") not in self.ACTIONS
            ):
                return None, self._error("INVALID_ACTION", "Action 格式或內容不支援。")
        return {
            "rule_key": payload.get("rule_key"),
            "name": str(payload["name"]).strip(),
            "description": payload.get("description", ""),
            "enabled": bool(payload.get("enabled", False)),
            "trigger_type": payload["trigger_type"],
            "conditions_json": conditions,
            "actions_json": actions,
            "condition_logic": logic,
            "cooldown_seconds": max(
                int(payload.get("cooldown_seconds") or self.default_cooldown), 0
            ),
            "priority": int(payload.get("priority", 100)),
            "timezone": payload.get("timezone", "Asia/Taipei"),
            "start_time": payload.get("start_time"),
            "end_time": payload.get("end_time"),
            "days_of_week_json": payload.get("days_of_week_json") or [],
            "next_run_at": payload.get("next_run_at"),
            "development_seed": bool(payload.get("development_seed", False)),
        }, None

    @staticmethod
    def _error(code, message):
        return {"code": code, "message": message}
