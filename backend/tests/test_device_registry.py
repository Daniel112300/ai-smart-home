import unittest

from app import create_app
from app.clients.mock_esp_claw_client import MockEspClawClient
from app.repositories.mock_repository import MockRepository


class DeviceRegistryApiTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "USE_MOCK_REPOSITORY": True,
            "CORS_ORIGINS": ["http://localhost:5173"],
            "ESP_CLAW_MODE": "mock",
        })
        self.client = self.app.test_client()
        self.services = self.app.extensions["services"]

    def draft_payload(self, **overrides):
        payload = {
            "name": "Desk Lamp",
            "device_key": "desk_lamp",
            "device_type": "relay_light",
            "capabilities": ["switch"],
            "port_key": "PORT_A",
            "connection_type": "wired",
            "metadata": {"location": "書房"},
        }
        payload.update(overrides)
        return payload

    def create_draft(self, **overrides):
        return self.client.post(
            "/api/v1/device-provisioning/drafts",
            json=self.draft_payload(**overrides),
        )

    def test_lists_available_ports(self):
        response = self.client.get("/api/v1/ports?status=available")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.get_json()["data"]), 4)
        self.assertNotIn("gpio_number", response.get_json()["data"][0])

    def test_filters_ports_by_device_type(self):
        response = self.client.get("/api/v1/ports?device_type=ir_device")
        self.assertEqual(
            [item["port_key"] for item in response.get_json()["data"]],
            ["PORT_D"],
        )

    def test_creates_draft_device_and_history_with_timezone(self):
        response = self.create_draft()
        self.assertEqual(response.status_code, 201)
        device = response.get_json()["data"]["device"]
        self.assertEqual(device["provisioning_status"], "draft")
        history = self.client.get(
            f"/api/v1/device-provisioning/{device['device_id']}/history"
        ).get_json()["data"]
        self.assertEqual(history[0]["step"], "draft_created")
        self.assertTrue(history[0]["created_at"].endswith("Z"))

    def test_incompatible_port_returns_error(self):
        response = self.create_draft(
            device_key="bad_sensor",
            device_type="sensor",
            capabilities=["temperature_sensor"],
            port_key="PORT_A",
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.get_json()["error"]["code"], "PORT_NOT_COMPATIBLE")

    def test_assigned_port_cannot_be_reused(self):
        self.assertEqual(self.create_draft().status_code, 201)
        response = self.create_draft(device_key="second_lamp", name="Second Lamp")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()["error"]["code"], "PORT_NOT_AVAILABLE")

    def test_reserved_gpio_cannot_be_assigned(self):
        self.services.repository.ports[0]["gpio_number"] = 0
        response = self.create_draft()
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.get_json()["error"]["code"], "RESERVED_GPIO")

    def test_mock_esp_claw_create_success(self):
        result = MockEspClawClient().create_skill({"device_id": "test"})
        self.assertTrue(result["success"])
        self.assertTrue(result["simulated"])
        self.assertTrue(result["skill_reference"].startswith("mock-skill-"))

    def test_mock_esp_claw_test_failure_releases_port(self):
        device = self.create_draft().get_json()["data"]["device"]
        response = self.client.post(
            f"/api/v1/device-provisioning/{device['device_id']}/test",
            json={"simulate_test_failure": True},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.get_json()["error"]["code"], "DEVICE_TEST_FAILED")
        self.assertEqual(self.services.repository.get_port("PORT_A")["status"], "available")
        history = self.services.repository.list_provisioning_history(device["device_id"])
        self.assertTrue(any(item["step"] == "failed" for item in history))

    def test_failed_device_can_change_port_and_retry(self):
        device = self.create_draft().get_json()["data"]["device"]
        self.client.post(
            f"/api/v1/device-provisioning/{device['device_id']}/test",
            json={"simulate_test_failure": True},
        )
        response = self.client.post(
            f"/api/v1/device-provisioning/{device['device_id']}/test",
            json={"port_key": "PORT_B"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"]["device"]["port_key"], "PORT_B")
        self.assertEqual(self.services.repository.get_port("PORT_A")["status"], "available")
        self.assertEqual(self.services.repository.get_port("PORT_B")["status"], "testing")

    def test_successful_activation_assigns_port(self):
        device = self.create_draft().get_json()["data"]["device"]
        test_response = self.client.post(
            f"/api/v1/device-provisioning/{device['device_id']}/test",
            json={},
        )
        self.assertEqual(test_response.status_code, 200)
        response = self.client.post(
            f"/api/v1/device-provisioning/{device['device_id']}/activate",
            json={},
        )
        self.assertEqual(response.status_code, 200)
        activated = response.get_json()["data"]["device"]
        self.assertEqual(activated["provisioning_status"], "active")
        self.assertTrue(activated["enabled"])
        self.assertEqual(self.services.repository.get_port("PORT_A")["status"], "assigned")

    def test_inactive_device_cannot_use_daily_control(self):
        device = self.create_draft().get_json()["data"]["device"]
        response = self.client.post(
            f"/api/v1/devices/{device['device_id']}/actions",
            json={"action": "turn_on", "source": "device_page"},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()["error"]["code"], "DEVICE_NOT_ACTIVE")
        enable_response = self.client.post(
            f"/api/v1/devices/{device['device_id']}/enable",
            json={"source": "device_page"},
        )
        self.assertEqual(enable_response.status_code, 409)
        self.assertEqual(enable_response.get_json()["error"]["code"], "DEVICE_NOT_ACTIVE")

    def test_active_device_uses_fixed_adapter_without_esp_claw(self):
        device = self.create_draft().get_json()["data"]["device"]
        self.client.post(f"/api/v1/device-provisioning/{device['device_id']}/test", json={})
        self.client.post(f"/api/v1/device-provisioning/{device['device_id']}/activate", json={})
        skill_count = len(self.services.esp_claw.skills)
        response = self.client.post(
            f"/api/v1/devices/{device['device_id']}/actions",
            json={"action": "turn_on", "source": "device_page"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.services.esp_claw.skills), skill_count)

    def test_registry_service_reserved_interfaces(self):
        self.assertIsNotNone(
            self.services.device_registry.find_device_by_name("客廳燈")
        )
        self.assertGreater(
            len(self.services.device_registry.find_devices_by_capability("switch")),
            0,
        )
        self.assertGreater(
            len(self.services.device_registry.get_controllable_devices()),
            0,
        )
        self.assertEqual(
            self.services.device_registry.resolve_device_reference(
                "living_room_light"
            )["device_key"],
            "living_room_light",
        )

    def test_transaction_failure_leaves_no_partial_draft(self):
        repository = MockRepository()
        original = repository.add_provisioning_history

        def fail_history(*_args, **_kwargs):
            raise RuntimeError("forced transaction failure")

        repository.add_provisioning_history = fail_history
        payload = self.draft_payload()
        payload["provisioning_source"] = "manual"
        with self.assertRaises(RuntimeError):
            repository.create_provisioning_draft(payload)
        repository.add_provisioning_history = original
        self.assertIsNone(repository.get_device("desk_lamp"))
        self.assertEqual(repository.get_port("PORT_A")["status"], "available")

    def test_mysql_repository_provisioning_methods_exist(self):
        repository = self.services.repository
        for method in (
            "create_provisioning_draft",
            "begin_provisioning_test",
            "activate_provisioned_device",
            "fail_provisioning",
            "list_provisioning_history",
        ):
            self.assertTrue(callable(getattr(repository, method)))


if __name__ == "__main__":
    unittest.main()
