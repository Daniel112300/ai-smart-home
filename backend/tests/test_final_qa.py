from io import BytesIO
import unittest

from app import create_app


class FinalQaTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "USE_MOCK_REPOSITORY": True,
            "AI_PROVIDER": "mock",
            "SPEECH_PROVIDER": "mock",
        })
        self.client = self.app.test_client()

    def test_mock_ai_uses_decision_context(self):
        response = self.client.post(
            "/api/v1/ai/chat", json={"message": "目前家裡狀況如何？"}
        )
        data = response.get_json()["data"]
        self.assertEqual(response.status_code, 200)
        self.assertIn("27.2°C", data["assistant_message"])
        self.assertIn("63%", data["assistant_message"])
        self.assertIn("家中有人", data["assistant_message"])
        self.assertIn("今日剩餘預算", data["assistant_message"])
        self.assertIn("AI 建議", data["assistant_message"])

    def test_mock_tool_call_confirm_updates_device_and_history(self):
        response = self.client.post(
            "/api/v1/ai/chat", json={"message": "幫我開冷氣"}
        ).get_json()["data"]
        self.assertEqual(response["tool_calls"][0]["name"], "control_device")
        pending = response["pending_actions"][0]
        confirmed = self.client.post(
            f"/api/v1/ai/actions/{pending['action_id']}/confirm", json={}
        )
        self.assertEqual(confirmed.status_code, 200)
        self.assertEqual(
            confirmed.get_json()["data"]["action"]["status"], "succeeded"
        )
        history = self.client.get("/api/v1/history").get_json()["data"]["items"]
        self.assertTrue(any(item["source"] == "ai_chat" for item in history))

    def test_mock_voice_runs_agent_without_openai_key(self):
        response = self.client.post(
            "/api/v1/voice/agent",
            data={
                "audio": (BytesIO(b"mock-audio"), "voice.webm", "audio/webm")
            },
            content_type="multipart/form-data",
        )
        data = response.get_json()["data"]
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data["transcript"], "幫我開冷氣")
        self.assertEqual(data["pending_actions"][0]["tool_name"], "control_device")

    def test_repeated_autonomous_evaluation_does_not_duplicate_timeline(self):
        services = self.app.extensions["services"]
        services.hardware_provider.scenario = "high_temperature"
        services.hardware_sensor_sync.sync()
        first = self.client.post("/api/v1/autonomous/evaluate").get_json()["data"]
        second = self.client.post("/api/v1/autonomous/evaluate").get_json()["data"]
        self.assertTrue(first)
        self.assertEqual(second, [])
        events = self.client.get("/api/v1/autonomous/events").get_json()["data"]
        heat_events = [
            item for item in events
            if item["event_type"] == "temperature_threshold_crossed"
        ]
        self.assertEqual(len(heat_events), 1)


if __name__ == "__main__":
    unittest.main()
