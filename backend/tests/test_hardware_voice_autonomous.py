import io
import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app import create_app
from app.providers.hardware.base import HardwareProviderError
from app.providers.hardware.esp32_http import Esp32HttpHardwareProvider
from app.providers.hardware.mock import MockHardwareProvider
from app.services.autonomous_event_detector import AutonomousEventDetector
from app.services.autonomous_policy_service import AutonomousPolicyService


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


class HardwareVoiceAutonomousTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True, "USE_MOCK_REPOSITORY": True,
            "HARDWARE_PROVIDER": "mock", "SPEECH_PROVIDER": "mock",
            "DEMO_MODE": False,
        })
        self.client = self.app.test_client()
        self.services = self.app.extensions["services"]

    def audio(self):
        return {"audio": (io.BytesIO(b"RIFF mock audio"), "voice.wav")}

    def test_mock_hardware_provider_success(self):
        result = MockHardwareProvider().execute_device_action(
            "fan", "turn_on"
        )
        self.assertTrue(result["success"])
        self.assertEqual(result["state"], "on")

    def test_mock_hardware_provider_offline(self):
        with self.assertRaises(HardwareProviderError):
            MockHardwareProvider("offline").get_status()

    def test_device_action_whitelist(self):
        provider = MockHardwareProvider()
        with self.assertRaises(HardwareProviderError):
            provider.execute_device_action("unknown", "turn_on")
        with self.assertRaises(HardwareProviderError):
            provider.execute_device_action("fan", "set_gpio")

    def test_esp32_provider_sends_token_without_exposing_it(self):
        captured = {}

        def opener(request, timeout):
            captured["authorization"] = request.headers.get("Authorization")
            captured["url"] = request.full_url
            return FakeResponse({
                "success": True, "device": "fan", "action": "turn_on",
                "state": "on", "timestamp": "2030-01-01T00:00:00Z",
            })

        provider = Esp32HttpHardwareProvider({
            "ESP32_BASE_URL": "http://esp32.test",
            "ESP32_API_TOKEN": "private-token",
            "ESP32_TIMEOUT_SECONDS": 1,
        }, opener)
        result = provider.execute_device_action("fan", "turn_on")
        self.assertEqual(result["state"], "on")
        self.assertEqual(captured["authorization"], "Bearer private-token")
        self.assertNotIn("private-token", captured["url"])

    def test_sensor_sync_enters_existing_pipeline(self):
        response = self.client.post("/api/v1/hardware/sync")
        self.assertEqual(response.status_code, 200)
        environment = self.client.get("/api/v1/environment/latest").get_json()["data"]
        self.assertEqual(environment["temperature"]["value"], 27.2)
        self.assertTrue(self.services.repository.hardware_sync_logs)

    def test_hardware_status_and_sensor_api(self):
        self.assertEqual(self.client.get("/api/v1/hardware/status").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/hardware/sensors").status_code, 200)

    def test_voice_upload_validation(self):
        missing = self.client.post("/api/v1/voice/transcribe")
        self.assertEqual(missing.status_code, 422)
        invalid = self.client.post(
            "/api/v1/voice/transcribe",
            data={"audio": (io.BytesIO(b"bad"), "voice.txt")},
            content_type="multipart/form-data",
        )
        self.assertEqual(invalid.status_code, 422)

    def test_mock_speech_transcription_and_tts(self):
        result = self.client.post(
            "/api/v1/voice/transcribe", data=self.audio(),
            content_type="multipart/form-data",
        )
        self.assertEqual(result.status_code, 200)
        self.assertIn("transcript", result.get_json()["data"])
        tts = self.client.post(
            "/api/v1/voice/synthesize", json={"text": "你好"}
        )
        self.assertEqual(tts.status_code, 200)
        self.assertFalse(tts.get_json()["data"]["audio_available"])

    def test_voice_to_agent_flow(self):
        result = self.client.post(
            "/api/v1/voice/agent", data=self.audio(),
            content_type="multipart/form-data",
        )
        self.assertEqual(result.status_code, 200)
        data = result.get_json()["data"]
        self.assertIn("assistant_message", data)
        self.assertIn("pending_actions", data)

    def test_esp32_voice_authentication(self):
        unauthorized = self.client.post(
            "/api/v1/voice/esp32", data=self.audio(),
            content_type="multipart/form-data",
        )
        self.assertEqual(unauthorized.status_code, 401)
        self.services.voice.esp32_token = "voice-token"
        authorized = self.client.post(
            "/api/v1/voice/esp32", data=self.audio(),
            headers={"Authorization": "Bearer voice-token"},
            content_type="multipart/form-data",
        )
        self.assertEqual(authorized.status_code, 200)

    def test_voice_transcript_not_stored_by_default(self):
        self.client.post(
            "/api/v1/voice/transcribe", data=self.audio(),
            content_type="multipart/form-data",
        )
        self.assertIsNone(self.services.repository.voice_requests[0]["transcript"])

    def test_autonomous_event_detection(self):
        events = AutonomousEventDetector().detect({
            "environment": {"indoor_temperature": 32, "indoor_humidity": 80},
            "presence": {"away": True},
            "weather": {"heat_warning": True},
            "budget": {"over_budget_risk": True},
        })
        types = {event["event_type"] for event in events}
        self.assertIn("temperature_threshold_crossed", types)
        self.assertIn("home_became_empty", types)
        self.assertIn("weather_heat_warning", types)

    def test_suggest_only_never_executes(self):
        repository = self.services.repository
        repository.update_autonomous_settings({"enabled": True, "mode": "suggest_only"})
        policy = AutonomousPolicyService(repository).evaluate(
            {"event_type": "home_became_empty"},
            {"device_id": "fan", "action": "turn_off"},
            {"weather": {}, "environment": {}},
        )
        self.assertFalse(policy["execute"])
        self.assertEqual(policy["blocked_reason"], "suggest_only")

    def test_safe_auto_allowed_and_blocked_actions(self):
        repository = self.services.repository
        repository.update_autonomous_settings({
            "enabled": True, "mode": "safe_auto", "cooldown_minutes": 0,
        })
        policy = AutonomousPolicyService(repository)
        allowed = policy.evaluate(
            {"event_type": "home_became_empty"},
            {"device_id": "fan", "action": "turn_off"},
            {"weather": {}, "environment": {}},
        )
        blocked = policy.evaluate(
            {"event_type": "temperature_threshold_crossed"},
            {"device_id": "fan", "action": "turn_on"},
            {"weather": {}, "environment": {}},
        )
        self.assertTrue(allowed["execute"])
        self.assertEqual(blocked["blocked_reason"], "safe_auto_policy")

    def test_full_auto_still_enforces_whitelist(self):
        repository = self.services.repository
        repository.update_autonomous_settings({"enabled": True, "mode": "full_auto"})
        result = AutonomousPolicyService(repository).evaluate(
            {"event_type": "temperature_threshold_crossed"},
            {"device_id": "unknown", "action": "turn_on"},
            {"weather": {}, "environment": {}},
        )
        self.assertEqual(result["blocked_reason"], "device_not_allowed")

    def test_daily_limit_sensor_stale_and_provider_blocks(self):
        repository = self.services.repository
        repository.update_autonomous_settings({
            "enabled": True, "mode": "full_auto", "daily_maximum_actions": 0,
        })
        policy = AutonomousPolicyService(repository)
        daily = policy.evaluate(
            {"event_type": "x"}, {"device_id": "fan", "action": "turn_off"},
            {"weather": {}, "environment": {}},
        )
        self.assertEqual(daily["blocked_reason"], "daily_limit")
        repository.update_autonomous_settings({"daily_maximum_actions": 10})
        stale = policy.evaluate(
            {"event_type": "x"}, {"device_id": "fan", "action": "turn_off"},
            {"weather": {}, "environment": {"stale": True}},
        )
        unavailable = policy.evaluate(
            {"event_type": "x"}, {"device_id": "fan", "action": "turn_off"},
            {"weather": {"connected": False}, "environment": {}},
        )
        self.assertEqual(stale["blocked_reason"], "sensor_stale")
        self.assertEqual(unavailable["blocked_reason"], "provider_unavailable")

    def test_cooldown_and_duplicate_suppression(self):
        repository = self.services.repository
        repository.update_autonomous_settings({
            "enabled": True, "mode": "full_auto", "cooldown_minutes": 30,
        })
        action = {"device_id": "fan", "action": "turn_off"}
        repository.add_autonomous_event({
            "event_key": "old", "event_type": "home_became_empty",
            "status": "executed", "context": {}, "action": action,
            "created_at": datetime.now(timezone.utc),
        })
        result = AutonomousPolicyService(repository).evaluate(
            {"event_type": "home_became_empty"}, action,
            {"weather": {}, "environment": {}},
        )
        self.assertEqual(result["blocked_reason"], "cooldown")

    def test_target_state_skip(self):
        repository = self.services.repository
        repository.update_autonomous_settings({
            "enabled": True, "mode": "full_auto", "cooldown_minutes": 0,
        })
        self.services.hardware_provider.scenario = "high_temperature"
        self.client.post("/api/v1/hardware/sync")
        events = self.client.post("/api/v1/autonomous/evaluate").get_json()["data"]
        self.assertTrue(events)
        self.assertIn(events[0]["status"], {"executed", "skipped"})

    def test_demo_scenario_and_health_degraded_shape(self):
        demo_app = create_app({
            "TESTING": True, "USE_MOCK_REPOSITORY": True, "DEMO_MODE": True,
            "HARDWARE_PROVIDER": "esp32_http", "SPEECH_PROVIDER": "openai",
            "AI_PROVIDER": "openai",
        })
        client = demo_app.test_client()
        result = client.post("/api/v1/demo/scenarios/high_temperature")
        self.assertEqual(result.status_code, 200)
        health = client.get("/api/v1/system/health").get_json()["data"]
        self.assertIn(health["status"], {"healthy", "degraded", "unavailable"})
        self.assertEqual(health["providers"]["hardware"]["status"], "Mock")
        self.assertEqual(health["providers"]["speech"]["status"], "Mock")

    def test_autonomous_api_crud(self):
        update = self.client.put("/api/v1/autonomous/settings", json={
            "enabled": True, "mode": "suggest_only",
            "allowed_devices": ["fan"], "allowed_actions": ["turn_off"],
        })
        self.assertEqual(update.status_code, 200)
        self.assertEqual(self.client.get("/api/v1/autonomous/status").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/autonomous/events").status_code, 200)

    def test_migration_and_deployment_files(self):
        root = Path(__file__).parents[2]
        migration = root / "backend/migrations/013_hardware_voice_autonomous.sql"
        text = migration.read_text(encoding="utf-8")
        for table in (
            "autonomous_settings", "autonomous_events",
            "voice_requests", "hardware_sync_logs",
        ):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {table}", text)
        for path in (
            "deploy/raspberry-pi/ai-smart-home-backend.service",
            "deploy/raspberry-pi/ai-smart-home-scheduler.service",
            "deploy/raspberry-pi/nginx.conf",
            "deploy/raspberry-pi/install.sh",
        ):
            self.assertTrue((root / path).exists())


if __name__ == "__main__":
    unittest.main()
