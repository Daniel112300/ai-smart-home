import unittest
from datetime import datetime, timedelta, timezone

from app import create_app
from app.services.condition_evaluator import (
    ConditionEvaluationError,
    ConditionEvaluator,
)


class ConditionEvaluatorTestCase(unittest.TestCase):
    def setUp(self):
        self.evaluator = ConditionEvaluator()
        self.context = {
            "environment": {
                "temperature": 29.5,
                "humidity": 63,
                "presence": True,
            },
            "time": {"local_time": "23:30"},
            "devices": {"air_conditioner": {"current_state": "off"}},
        }

    def check(self, operator, value, expected=True):
        result = self.evaluator.evaluate({
            "source": "environment",
            "field": "temperature",
            "operator": operator,
            "value": value,
        }, self.context)
        self.assertEqual(result, expected)

    def test_supported_comparison_operators(self):
        self.check("equals", 29.5)
        self.check("not_equals", 28)
        self.check("greater_than", 28)
        self.check("greater_than_or_equal", 29.5)
        self.check("less_than", 30)
        self.check("less_than_or_equal", 29.5)
        self.check("between", {"start": 28, "end": 30})
        self.check("in", [28, 29.5])

    def test_boolean_time_and_device_conditions(self):
        self.assertTrue(self.evaluator.evaluate({
            "source": "environment", "field": "presence",
            "operator": "is_true",
        }, self.context))
        self.assertTrue(self.evaluator.evaluate({
            "source": "time", "field": "local_time", "operator": "between",
            "value": {"start": "23:00", "end": "01:00"},
        }, self.context))
        self.assertTrue(self.evaluator.evaluate({
            "source": "device", "device_key": "air_conditioner",
            "field": "current_state", "operator": "equals", "value": "off",
        }, self.context))

    def test_invalid_condition_is_rejected_without_eval(self):
        with self.assertRaises(ConditionEvaluationError):
            self.evaluator.evaluate({
                "source": "environment", "field": "temperature",
                "operator": "__import__", "value": "os",
            }, self.context)


class AutomationEngineTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "USE_MOCK_REPOSITORY": True,
            "SENSOR_HARDWARE_MODE": "mock",
            "AUTOMATION_ENGINE_ENABLED": True,
            "AUTOMATION_DEFAULT_COOLDOWN_SECONDS": 300,
            "AUTOMATION_MAX_ACTIONS_PER_RULE": 10,
        })
        self.client = self.app.test_client()
        self.services = self.app.extensions["services"]
        self.repository = self.services.repository

    def payload(self, **updates):
        data = {
            "name": "測試高溫規則",
            "description": "測試規則",
            "enabled": True,
            "trigger_type": "sensor_change",
            "conditions_json": [{
                "source": "environment", "field": "temperature",
                "operator": "greater_than", "value": 28,
            }],
            "actions_json": [{
                "type": "device_control", "device_key": "air_conditioner",
                "action": "turn_on",
            }],
            "condition_logic": "all",
            "cooldown_seconds": 300,
            "timezone": "Asia/Taipei",
            "days_of_week_json": [],
        }
        data.update(updates)
        return data

    def context(self, temperature=29, humidity=63, presence=True):
        return {
            "environment": {
                "temperature": temperature,
                "humidity": humidity,
                "presence": presence,
            },
            "devices": {
                item["device_key"]: item
                for item in self.repository.list_registry_devices({})
            },
            "time": {
                "local_time": "20:00",
                "weekday": datetime.now().weekday(),
                "timezone": "Asia/Taipei",
            },
        }

    def create_rule(self, **updates):
        rule, error = self.services.automations.create_rule(self.payload(**updates))
        self.assertIsNone(error)
        return rule

    def test_rule_crud_and_enable_disable(self):
        response = self.client.post("/api/v1/automations", json=self.payload())
        self.assertEqual(response.status_code, 201)
        rule = response.get_json()["data"]
        self.assertEqual(self.client.get(f"/api/v1/automations/{rule['id']}").status_code, 200)
        updated = self.client.put(
            f"/api/v1/automations/{rule['id']}",
            json=self.payload(name="更新名稱"),
        )
        self.assertEqual(updated.get_json()["data"]["name"], "更新名稱")
        self.assertFalse(self.client.post(
            f"/api/v1/automations/{rule['id']}/disable"
        ).get_json()["data"]["enabled"])
        self.assertTrue(self.client.post(
            f"/api/v1/automations/{rule['id']}/enable"
        ).get_json()["data"]["enabled"])
        self.assertTrue(self.client.delete(
            f"/api/v1/automations/{rule['id']}"
        ).get_json()["data"]["deleted"])

    def test_invalid_rule_condition_and_action(self):
        invalid_condition = self.payload(conditions_json=[{
            "source": "environment", "field": "temperature",
            "operator": "python_eval", "value": 1,
        }])
        response = self.client.post("/api/v1/automations", json=invalid_condition)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.get_json()["error"]["code"], "INVALID_CONDITION")
        response = self.client.post("/api/v1/automations", json=self.payload(
            actions_json=[{"type": "url", "device_key": "x", "action": "call"}]
        ))
        self.assertEqual(response.get_json()["error"]["code"], "INVALID_ACTION")

    def test_temperature_presence_all_and_any_logic(self):
        conditions = [
            {"source": "environment", "field": "temperature",
             "operator": "greater_than", "value": 28},
            {"source": "environment", "field": "presence",
             "operator": "equals", "value": True},
        ]
        all_rule = self.create_rule(conditions_json=conditions, condition_logic="all")
        self.assertTrue(
            self.services.automation_engine.evaluate_rule(
                all_rule, self.context()
            )["matched"]
        )
        self.assertFalse(
            self.services.automation_engine.evaluate_rule(
                all_rule, self.context(presence=False)
            )["matched"]
        )
        any_rule = self.create_rule(conditions_json=conditions, condition_logic="any")
        self.assertTrue(
            self.services.automation_engine.evaluate_rule(
                any_rule, self.context(presence=False)
            )["matched"]
        )

    def test_success_uses_device_service_and_control_history(self):
        rule = self.create_rule()
        result = self.services.automation_engine.execute_rule(rule, self.context())
        self.assertEqual(result["status"], "success")
        self.assertEqual(self.repository.get_device("air_conditioner")["status"], "on")
        history = self.repository.get_latest_control_history(
            "air_conditioner", "automation"
        )
        self.assertIsNotNone(history)
        self.assertEqual(history["source"], "automation")

    def test_target_state_reached_is_skipped_without_hardware_action(self):
        self.repository.update_device("air_conditioner", {"status": "on"})
        rule = self.create_rule()
        before = len(self.repository.list_control_history())
        result = self.services.automation_engine.execute_rule(rule, self.context())
        self.assertEqual(result["actions"][0]["error_code"], "TARGET_STATE_ALREADY_REACHED")
        self.assertEqual(len(self.repository.list_control_history()), before)

    def test_stale_or_invalid_sensor_skips_execution(self):
        rule = self.create_rule()
        context = self.context(temperature=None)
        result = self.services.automation_engine.execute_rule(rule, context)
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["error_code"], "SENSOR_DATA_UNAVAILABLE")

    def test_disabled_rule_does_not_execute(self):
        rule = self.create_rule(enabled=False)
        result = self.services.automation_engine.execute_rule(rule, self.context())
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["error_code"], "AUTOMATION_DISABLED")

    def test_cooldown_prevents_repeated_execution(self):
        rule = self.create_rule()
        rule["last_triggered_at"] = datetime.now(timezone.utc) - timedelta(seconds=5)
        self.repository.update_automation_rule(rule["id"], rule)
        result = self.services.automation_engine.execute_rule(rule, self.context())
        self.assertEqual(result["error_code"], "AUTOMATION_COOLDOWN_ACTIVE")

    def test_execution_lock_prevents_parallel_rule(self):
        rule = self.create_rule()
        lock = self.services.automation_engine._rule_lock(rule["id"])
        lock.acquire()
        try:
            result = self.services.automation_engine.execute_rule(rule, self.context())
        finally:
            lock.release()
        self.assertEqual(result["error_code"], "AUTOMATION_ALREADY_RUNNING")

    def test_partial_success_is_recorded(self):
        rule = self.create_rule(actions_json=[
            {"type": "device_control", "device_key": "living_room_light",
             "action": "turn_on"},
            {"type": "device_control", "device_key": "missing_device",
             "action": "turn_on"},
        ])
        result = self.services.automation_engine.execute_rule(rule, self.context())
        self.assertEqual(result["status"], "partial_success")
        self.assertEqual(len(result["actions"]), 2)

    def test_manual_test_does_not_execute_and_manual_run_does(self):
        rule = self.create_rule(conditions_json=[{
            "source": "environment", "field": "temperature",
            "operator": "greater_than", "value": 20,
        }])
        before = self.repository.get_device("air_conditioner")["status"]
        test = self.client.post(f"/api/v1/automations/{rule['id']}/test")
        self.assertEqual(test.status_code, 200)
        self.assertFalse(test.get_json()["data"]["executed"])
        self.assertEqual(self.repository.get_device("air_conditioner")["status"], before)
        run = self.client.post(f"/api/v1/automations/{rule['id']}/run")
        self.assertEqual(run.status_code, 200)
        self.assertEqual(run.get_json()["data"]["status"], "success")

    def test_weekday_and_time_window(self):
        weekday = datetime.now().weekday()
        rule = self.create_rule(
            trigger_type="schedule",
            start_time="19:00",
            end_time="21:00",
            days_of_week_json=[weekday],
        )
        result = self.services.automation_engine.execute_rule(rule, self.context())
        self.assertIn(result["status"], {"success", "skipped"})
        rule["days_of_week_json"] = [(weekday + 1) % 7]
        result = self.services.automation_engine.execute_rule(rule, self.context())
        self.assertEqual(result["error_code"], "SCHEDULE_NOT_MATCHED")

    def test_engine_disabled(self):
        self.services.automation_engine.enabled = False
        response = self.client.post("/api/v1/automation-engine/evaluate")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.get_json()["error"]["code"], "AUTOMATION_ENGINE_DISABLED"
        )

    def test_mysql_repository_automation_contract_exists(self):
        from app.repositories.mysql_repository import MySqlRepository
        for method in (
            "list_automation_rules", "create_automation_rule",
            "create_automation_execution", "create_automation_execution_action",
            "get_automation_engine_status",
        ):
            self.assertTrue(callable(getattr(MySqlRepository, method)))


if __name__ == "__main__":
    unittest.main()
