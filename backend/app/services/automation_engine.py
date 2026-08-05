from datetime import datetime, timezone
from threading import Lock
from zoneinfo import ZoneInfo

from app.services.condition_evaluator import ConditionEvaluationError


class AutomationEngine:
    ACTIONS = {"turn_on", "turn_off", "enable", "disable"}

    def __init__(
        self,
        repository,
        sensor_service,
        device_control_service,
        device_registry,
        evaluator,
        config,
    ):
        self.repository = repository
        self.sensors = sensor_service
        self.devices = device_control_service
        self.registry = device_registry
        self.evaluator = evaluator
        self.enabled = config["AUTOMATION_ENGINE_ENABLED"]
        self.default_cooldown = config["AUTOMATION_DEFAULT_COOLDOWN_SECONDS"]
        self.max_actions = config["AUTOMATION_MAX_ACTIONS_PER_RULE"]
        self.evaluation_interval = config["AUTOMATION_EVALUATION_INTERVAL_SECONDS"]
        self.schedule_interval = config["AUTOMATION_SCHEDULE_INTERVAL_SECONDS"]
        self.timezone = ZoneInfo(config["APP_TIMEZONE"])
        self._locks = {}
        self._locks_guard = Lock()

    def evaluate_rule(self, rule, context):
        conditions = rule.get("conditions_json") or []
        results = [self.evaluator.evaluate(item, context) for item in conditions]
        matched = all(results) if rule.get("condition_logic", "all") == "all" else any(results)
        return {"matched": matched, "conditions": results}

    def evaluate_enabled_rules(self, trigger_type=None, context=None):
        if not self.enabled:
            return self._error("AUTOMATION_ENGINE_DISABLED", "Automation Engine 已停用。")
        context = context or self._build_context()
        executions = []
        for rule in self.repository.list_automation_rules({"enabled": True}):
            if trigger_type and rule["trigger_type"] not in {trigger_type, "interval"}:
                continue
            executions.append(self.execute_rule(rule, context, trigger_source=trigger_type or "engine"))
        self.repository.update_automation_engine_status({
            "last_evaluation_at": self._now(),
            "last_error_code": None,
        })
        return {"executions": executions}

    def execute_rule(self, rule, context, trigger_source="engine", force=False):
        now = self._now()
        if not self.enabled:
            return self._skipped(rule, context, trigger_source, "AUTOMATION_ENGINE_DISABLED")
        if not force and not rule.get("enabled"):
            return self._skipped(rule, context, trigger_source, "AUTOMATION_DISABLED")
        if not self._within_schedule(rule, now):
            return self._skipped(rule, context, trigger_source, "SCHEDULE_NOT_MATCHED")
        if not force and self._cooldown_active(rule, now):
            return self._skipped(rule, context, trigger_source, "AUTOMATION_COOLDOWN_ACTIVE")

        lock = self._rule_lock(rule["id"])
        if not lock.acquire(blocking=False):
            return self._skipped(rule, context, trigger_source, "AUTOMATION_ALREADY_RUNNING")
        try:
            unavailable = self._sensor_unavailable(rule, context)
            if unavailable:
                return self._skipped(rule, context, trigger_source, "SENSOR_DATA_UNAVAILABLE")
            try:
                condition_result = self.evaluate_rule(rule, context)
            except (ConditionEvaluationError, TypeError, KeyError) as error:
                return self._failed(rule, context, trigger_source, "INVALID_CONDITION", str(error))
            self.repository.touch_automation_evaluated(rule["id"], now)
            if not condition_result["matched"]:
                return self._skipped(
                    rule, context, trigger_source, "CONDITION_NOT_MATCHED", condition_result
                )
            execution = self.repository.create_automation_execution({
                "rule_id": rule["id"],
                "trigger_type": rule["trigger_type"],
                "trigger_source": trigger_source,
                "status": "running",
                "condition_result": True,
                "context_json": context,
                "started_at": now,
                "message": "Automation 執行中。",
            })
            action_results = [
                self.execute_action(action, rule, execution["id"])
                for action in rule["actions_json"][:self.max_actions]
            ]
            successful = sum(item["result"] == "success" for item in action_results)
            failed = sum(item["result"] == "failed" for item in action_results)
            status = "failed" if failed and not successful else "partial_success" if failed else "success"
            message = "Automation 執行完成。" if status == "success" else "Automation Action 部分或全部失敗。"
            result = self.repository.complete_automation_execution(
                execution["id"], status, self._now(),
                "AUTOMATION_EXECUTION_FAILED" if failed else None, message,
            )
            if successful:
                self.repository.touch_automation_triggered(rule["id"], self._now())
            self.repository.update_automation_engine_status({
                "last_successful_run_at": self._now() if successful else None,
                "last_failed_run_at": self._now() if failed else None,
                "last_error_code": "AUTOMATION_EXECUTION_FAILED" if failed else None,
            })
            return {**result, "actions": action_results}
        finally:
            lock.release()

    def execute_action(self, action, rule, execution_id):
        device_key = action.get("device_key")
        action_name = action.get("action")
        device = self.repository.get_registry_device(device_key) if device_key else None
        if not device or device.get("provisioning_status") != "active":
            return self._record_action(
                execution_id, device_key, action_name, None, None,
                "failed", "DEVICE_NOT_AVAILABLE", "Device 不可用。",
            )
        if action_name not in self.ACTIONS:
            return self._record_action(
                execution_id, device_key, action_name, device.get("status"), None,
                "failed", "INVALID_ACTION", "Action 不支援。",
            )
        previous = device.get("status")
        requested = {
            "turn_on": "on",
            "turn_off": "off",
            "enable": "enabled",
            "disable": "disabled",
        }.get(action_name)
        target_reached = (
            previous == requested
            if action_name in {"turn_on", "turn_off"}
            else device.get("enabled") is (action_name == "enable")
        )
        if target_reached:
            return self._record_action(
                execution_id, device_key, action_name, previous, requested,
                "skipped", "TARGET_STATE_ALREADY_REACHED", "目標 State 已達成。",
            )
        if action_name in {"turn_on", "turn_off"}:
            response, error = self.devices.execute_action(
                device_key, action_name, "automation", parameters={}
            )
        else:
            response, error = self.devices.set_enabled(
                device_key, action_name == "enable", "automation"
            )
        if error:
            return self._record_action(
                execution_id, device_key, action_name, previous, requested,
                "failed", error["code"], error["message"],
            )
        updated = response["device"]
        history = self.repository.get_latest_control_history(device_key, "automation")
        return self._record_action(
            execution_id, device_key, action_name, previous,
            updated.get("status"), "success", None, "Action 執行成功。",
            history.get("control_history_id") if history else None,
        )

    def run_manual(self, rule_id):
        rule = self.repository.get_automation_rule(rule_id)
        if not rule:
            return None, self._error("AUTOMATION_NOT_FOUND", "找不到 Automation Rule。")
        return self.execute_rule(rule, self._build_context(), "manual", force=True), None

    def test_rule(self, rule_id):
        rule = self.repository.get_automation_rule(rule_id)
        if not rule:
            return None, self._error("AUTOMATION_NOT_FOUND", "找不到 Automation Rule。")
        context = self._build_context()
        try:
            evaluation = self.evaluate_rule(rule, context)
        except (ConditionEvaluationError, TypeError, KeyError) as error:
            return None, self._error("INVALID_CONDITION", str(error))
        actions = []
        for action in rule["actions_json"]:
            device = self.repository.get_registry_device(action.get("device_key"))
            actions.append({
                "action": action,
                "valid": bool(
                    device and device.get("provisioning_status") == "active"
                    and action.get("action") in self.ACTIONS
                ),
                "device": device.get("device_key") if device else None,
            })
        return {"condition": evaluation, "actions": actions, "executed": False}, None

    def process_sensor_update(self, sensor_context=None):
        return self.evaluate_enabled_rules("sensor_change", sensor_context)

    def process_scheduled_rules(self):
        return self.evaluate_enabled_rules("schedule")

    def get_engine_status(self):
        status = self.repository.get_automation_engine_status() or {}
        return {
            **status,
            "status": "running" if self.enabled else "disabled",
            "active_rule_count": len(self.repository.list_automation_rules({"enabled": True})),
            "running_execution_count": self.repository.count_running_automation_executions(),
            "evaluation_interval_seconds": self.evaluation_interval,
            "schedule_interval_seconds": self.schedule_interval,
        }

    def _build_context(self):
        environment = self.sensors.get_automation_context()
        now = self._now().astimezone(self.timezone)
        return {
            "environment": environment,
            "devices": {
                item["device_key"]: item
                for item in self.repository.list_registry_devices({})
            },
            "time": {
                "local_time": now.strftime("%H:%M"),
                "weekday": now.weekday(),
                "timezone": str(self.timezone),
            },
            "evaluated_at": self._now(),
        }

    def _sensor_unavailable(self, rule, context):
        for condition in rule.get("conditions_json", []):
            if condition.get("source") != "environment":
                continue
            item = context.get("environment", {}).get(condition.get("field"))
            if item is None:
                return True
        return False

    def _within_schedule(self, rule, now):
        local = now.astimezone(ZoneInfo(rule.get("timezone") or str(self.timezone)))
        days = rule.get("days_of_week_json") or []
        if days and local.weekday() not in days:
            return False
        if rule.get("start_time") and rule.get("end_time"):
            return self.evaluator._between(
                local.strftime("%H:%M"),
                {"start": str(rule["start_time"])[:5], "end": str(rule["end_time"])[:5]},
            )
        return True

    def _cooldown_active(self, rule, now):
        last = rule.get("last_triggered_at")
        if not last:
            return False
        if last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        cooldown = rule.get("cooldown_seconds") or self.default_cooldown
        return (now - last).total_seconds() < cooldown

    def _skipped(self, rule, context, source, reason, condition=None):
        return self.repository.create_automation_execution({
            "rule_id": rule["id"],
            "trigger_type": rule["trigger_type"],
            "trigger_source": source,
            "status": "skipped",
            "condition_result": condition,
            "context_json": context,
            "started_at": self._now(),
            "completed_at": self._now(),
            "error_code": reason,
            "message": reason,
        })

    def _failed(self, rule, context, source, code, message):
        return self.repository.create_automation_execution({
            "rule_id": rule["id"], "trigger_type": rule["trigger_type"],
            "trigger_source": source, "status": "failed",
            "condition_result": False, "context_json": context,
            "started_at": self._now(), "completed_at": self._now(),
            "error_code": code, "message": message,
        })

    def _record_action(
        self, execution_id, device_id, action, previous, requested,
        result, error_code, message, control_history_id=None,
    ):
        return self.repository.create_automation_execution_action({
            "execution_id": execution_id, "device_id": device_id,
            "action": action, "previous_state": previous,
            "requested_state": requested, "result": result,
            "error_code": error_code, "message": message,
            "control_history_id": control_history_id,
        })

    def _rule_lock(self, rule_id):
        with self._locks_guard:
            return self._locks.setdefault(rule_id, Lock())

    @staticmethod
    def _now():
        return datetime.now(timezone.utc)

    @staticmethod
    def _error(code, message):
        return {"code": code, "message": message}
