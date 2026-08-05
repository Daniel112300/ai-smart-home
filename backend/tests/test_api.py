from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock
from urllib.error import URLError


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from app.repositories.mysql_repository import MySqlRepository


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        def offline_opener(_request, timeout):
            raise URLError("offline")

        self.client = create_app({
            "TESTING": True,
            "USE_MOCK_REPOSITORY": True,
            "ESP32_HTTP_OPENER": offline_opener,
        }).test_client()

    def test_health(self):
        response = self.client.get("/api/v1/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])

    def test_turn_on_success(self):
        response = self.client.post(
            "/api/v1/devices/living_room_light/actions",
            json={"action": "turn_on", "parameters": {}, "source": "device_page"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["data"]["device"]["status"], "on")
        self.assertTrue(payload["data"]["simulated"])

    def test_turn_off_success(self):
        self.client.post(
            "/api/v1/devices/living_room_light/actions",
            json={"action": "turn_on", "source": "dashboard"},
        )
        response = self.client.post(
            "/api/v1/devices/living_room_light/actions",
            json={"action": "turn_off", "source": "dashboard"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"]["device"]["status"], "off")

    def test_disabled_device_cannot_be_controlled(self):
        disable_response = self.client.post(
            "/api/v1/devices/living_room_light/disable",
            json={"source": "device_page"},
        )
        self.assertEqual(disable_response.status_code, 200)
        response = self.client.post(
            "/api/v1/devices/living_room_light/actions",
            json={"action": "turn_on", "source": "device_page"},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()["error"]["code"], "DEVICE_DISABLED")
        history_response = self.client.get("/api/v1/history?type=device_control")
        failed_entry = history_response.get_json()["data"]["items"][0]
        self.assertEqual(failed_entry["result"], "failed")
        self.assertEqual(failed_entry["error_code"], "DEVICE_DISABLED")
        self.assertEqual(failed_entry["previous_state"], failed_entry["new_state"])

    def test_missing_device(self):
        response = self.client.get("/api/v1/devices/not_found")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error"]["code"], "DEVICE_NOT_FOUND")

    def test_mvp_endpoints(self):
        endpoints = (
            "/api/v1/dashboard",
            "/api/v1/devices",
            "/api/v1/sensors",
            "/api/v1/automations",
            "/api/v1/history",
            "/api/v1/settings",
            "/api/v1/system-status",
        )
        for endpoint in endpoints:
            with self.subTest(endpoint=endpoint):
                response = self.client.get(endpoint)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.get_json()["success"])

    def test_ai_chat_uses_service_flow(self):
        response = self.client.post(
            "/api/v1/ai/messages",
            json={"message": "幫我開啟客廳燈"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"]["task"]["status"], "succeeded")

    def test_control_history_created(self):
        self.client.post(
            "/api/v1/devices/living_room_light/actions",
            json={"action": "turn_on", "source": "device_page"},
        )
        response = self.client.get("/api/v1/history?type=device_control")
        history = response.get_json()["data"]["items"]
        self.assertEqual(history[0]["device_id"], "living_room_light")
        self.assertEqual(history[0]["previous_state"], "off")
        self.assertEqual(history[0]["new_state"], "on")
        self.assertEqual(history[0]["source"], "device_page")

    def test_dashboard_returns_latest_control_history(self):
        self.client.post(
            "/api/v1/devices/relay_device/actions",
            json={"action": "turn_on", "source": "dashboard"},
        )
        response = self.client.get("/api/v1/dashboard")
        recent = response.get_json()["data"]["recent_history"]
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["device_id"], "relay_device")
        self.assertEqual(recent[0]["source"], "dashboard")

    def test_controller_status_and_system_status(self):
        controller_response = self.client.get("/api/v1/devices/fan/controller-status")
        controller = controller_response.get_json()["data"]
        self.assertEqual(controller_response.status_code, 200)
        self.assertEqual(controller["adapter"], "unconfigured")
        self.assertEqual(controller["controller_status"], "not_configured")
        self.assertIsNone(controller["last_checked"])

        system_response = self.client.get("/api/v1/system-status")
        esp32 = system_response.get_json()["data"]["esp32_controller"]
        self.assertIn(esp32["status"], {"unknown", "offline"})
        self.assertIn("response_time_ms", esp32)

    def test_api_timestamp_contains_timezone(self):
        self.client.post(
            "/api/v1/devices/living_room_light/actions",
            json={"action": "turn_on", "source": "dashboard"},
        )
        response = self.client.get("/api/v1/history?type=device_control")
        timestamp = response.get_json()["data"]["items"][0]["created_at"]
        self.assertTrue(timestamp.endswith("Z") or "+" in timestamp[-6:])

    def test_automation_toggle(self):
        response = self.client.patch(
            "/api/v1/automations/1/state",
            json={"enabled": False},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["data"]["enabled"])

    def test_mysql_repository_persist_control_syntax(self):
        repository = MySqlRepository({
            "DB_HOST": "127.0.0.1",
            "DB_PORT": 3306,
            "DB_NAME": "ai_smart_home",
            "DB_USER": "root",
            "DB_PASSWORD": "",
        })
        connection = MagicMock()
        connection.__enter__.return_value = connection
        connection.__exit__.return_value = False
        cursor = MagicMock()
        connection.cursor.return_value = cursor
        repository.connection = MagicMock(return_value=connection)
        repository.get_device = MagicMock(return_value={"device_id": "desk_lamp", "status": "on"})
        repository.list_control_history = MagicMock(return_value=[{"device_id": "desk_lamp"}])

        result = repository.persist_device_control(
            device_id="desk_lamp",
            action="turn_on",
            previous_state="off",
            new_state="on",
            source="device_page",
            result="success",
        )

        executed_sql = " ".join(call.args[0] for call in cursor.execute.call_args_list)
        self.assertIn("current_state", executed_sql)
        self.assertIn("control_history", executed_sql)
        connection.commit.assert_called_once()
        self.assertEqual(result["device"]["status"], "on")


if __name__ == "__main__":
    unittest.main()
