import unittest

from app import create_app


class AiDecisionEngineTestCase(unittest.TestCase):
    def create_test_app(self, scenario="normal"):
        return create_app({
            "TESTING": True,
            "USE_MOCK_REPOSITORY": True,
            "SENSOR_HARDWARE_MODE": "mock",
            "SENSOR_MOCK_SCENARIO": scenario,
        })

    def setUp(self):
        self.app = self.create_test_app()
        self.client = self.app.test_client()
        self.services = self.app.extensions["services"]

    def test_context_contains_all_required_sections(self):
        context = self.services.decision_engine.get_context()
        for key in (
            "environment", "weather", "calendar", "budget", "energy",
            "presence", "comfort", "devices", "automation", "memory",
        ):
            self.assertIn(key, context)
        self.assertEqual(context["weather"]["provider"], "mock")
        self.assertEqual(context["calendar"]["provider"], "mock")

    def test_high_temperature_presence_and_budget_recommends_ac(self):
        app = self.create_test_app("high_temperature")
        services = app.extensions["services"]
        before = services.repository.get_device("air_conditioner")["status"]
        decision = services.decision_engine.recommend()
        after = services.repository.get_device("air_conditioner")["status"]
        self.assertEqual(decision["recommendation"], "開啟冷氣")
        self.assertEqual(decision["confidence"], 0.95)
        self.assertEqual(decision["suggested_tool"]["action"], "turn_on")
        self.assertTrue(decision["suggested_tool"]["requires_confirmation"])
        self.assertEqual(decision["execution"]["status"], "not_executed")
        self.assertEqual(before, after)

    def test_normal_environment_returns_safe_recommendation(self):
        decision = self.services.decision_engine.recommend()
        self.assertEqual(decision["recommendation"], "維持目前狀態")
        self.assertIsNone(decision["suggested_tool"])

    def test_decision_history_persists_input_analysis_and_execution(self):
        decision = self.services.decision_engine.recommend()
        history = self.services.decision_engine.history()
        self.assertEqual(history[0]["id"], decision["id"])
        self.assertIn("environment", history[0]["input"])
        self.assertIn("comfort_score", history[0]["analysis"])
        self.assertEqual(history[0]["source"], "mock_decision_engine")

    def test_budget_and_energy_estimator_are_mock_and_deterministic(self):
        budget = self.services.decision_engine.budget()
        devices = self.services.devices.list_devices()
        first = self.services.energy_estimator.estimate(devices)
        second = self.services.energy_estimator.estimate(devices)
        self.assertEqual(budget["source"], "mock")
        self.assertEqual(first, second)
        self.assertIn("predicted_daily_kwh", first)

    def test_comfort_score_is_bounded(self):
        context = self.services.decision_engine.get_context()
        score = context["comfort"]["comfort_score"]
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)

    def test_weather_schedule_environment_and_budget_apis(self):
        for path in (
            "/api/v1/decision/context",
            "/api/v1/decision/recommendation",
            "/api/v1/decision/budget",
            "/api/v1/decision/environment",
            "/api/v1/decision/weather",
            "/api/v1/decision/schedule",
            "/api/v1/decision/history",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.get_json()["success"])

    def test_dashboard_contains_decision_summary(self):
        response = self.client.get("/api/v1/dashboard")
        decision = response.get_json()["data"]["decision"]
        self.assertIn("recommendation", decision)
        self.assertIn("comfort_score", decision)
        self.assertIn("energy_status", decision)

    def test_provider_architecture_defaults_to_mock(self):
        self.assertEqual(self.services.ai_provider.name, "mock")
        self.assertEqual(self.services.calendar_provider.name, "mock")
        self.assertEqual(self.services.weather_provider.name, "mock")
        self.assertEqual(self.services.speech_provider.name, "mock")

    def test_mysql_repository_decision_contract_exists(self):
        from app.repositories.mysql_repository import MySqlRepository
        for method in (
            "get_current_energy_budget", "get_comfort_preferences",
            "cache_schedule", "cache_weather", "save_decision_context",
            "save_decision_history", "list_decision_history",
        ):
            self.assertTrue(callable(getattr(MySqlRepository, method)))


if __name__ == "__main__":
    unittest.main()
