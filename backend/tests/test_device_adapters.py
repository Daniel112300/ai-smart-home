from pathlib import Path
import json
import socket
import sys
import unittest
from urllib.error import URLError


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.adapters.device_adapter_resolver import DeviceAdapterResolver
from app.adapters.esp32_http_device_adapter import Esp32HttpDeviceAdapter
from app.repositories.mock_repository import MockRepository
from app.services.device_control_service import DeviceControlService


class FakeResponse:
    def __init__(self, payload="", status=200):
        self.payload = payload.encode("utf-8")
        self.status = status

    def read(self):
        return self.payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False


class SequenceOpener:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, request, timeout):
        self.requests.append((request, timeout))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def adapter_config():
    return {
        "DEVICE_ADAPTER_DEFAULT": "mock",
        "ESP32_DEFAULT_HOST": "192.0.2.10",
        "ESP32_DEFAULT_PORT": 80,
        "ESP32_REQUEST_TIMEOUT_SECONDS": 0.1,
        "ESP32_ALLOW_SIMULATION_WHEN_OFFLINE": True,
    }


class Esp32HttpDeviceAdapterTestCase(unittest.TestCase):
    def setUp(self):
        self.device = MockRepository().get_device("fan")

    def test_http_success(self):
        opener = SequenceOpener(
            FakeResponse('{"success": true}'),
            FakeResponse('{"success": true, "device_id": "fan", "state": "on"}'),
        )
        adapter = Esp32HttpDeviceAdapter(
            {"host": "192.0.2.10", "port": 80, "timeout_seconds": 1},
            opener=opener,
        )

        result = adapter.execute_action(self.device, "turn_on")

        self.assertTrue(result["success"])
        self.assertFalse(result["simulated"])
        self.assertEqual(result["state"], "on")
        self.assertEqual(opener.requests[1][0].full_url, "http://192.0.2.10:80/fan/on")

    def test_http_post_and_plain_text_success(self):
        self.device["controller_http_method"] = "POST"
        opener = SequenceOpener(FakeResponse("ok"), FakeResponse("on"))
        adapter = Esp32HttpDeviceAdapter(
            {"host": "192.0.2.10", "port": 80, "timeout_seconds": 1},
            opener=opener,
        )

        result = adapter.execute_action(self.device, "turn_on")

        self.assertTrue(result["success"])
        self.assertEqual(opener.requests[1][0].method, "POST")
        self.assertEqual(
            json.loads(opener.requests[1][0].data.decode("utf-8"))["device_id"],
            "fan",
        )

    def test_timeout(self):
        def timeout_opener(_request, timeout):
            raise socket.timeout()

        adapter = Esp32HttpDeviceAdapter(
            {"host": "192.0.2.10", "port": 80, "timeout_seconds": 0.1},
            opener=timeout_opener,
        )

        result = adapter.execute_action(self.device, "turn_on")

        self.assertFalse(result["success"])
        self.assertEqual(result["code"], "DEVICE_CONTROLLER_TIMEOUT")

    def test_connection_failure(self):
        def offline_opener(_request, timeout):
            raise URLError("offline")

        adapter = Esp32HttpDeviceAdapter(
            {"host": "192.0.2.10", "port": 80, "timeout_seconds": 0.1},
            opener=offline_opener,
        )

        result = adapter.execute_action(self.device, "turn_on")

        self.assertFalse(result["success"])
        self.assertEqual(result["code"], "DEVICE_CONTROLLER_OFFLINE")

    def test_invalid_json(self):
        opener = SequenceOpener(FakeResponse('{"success": true}'), FakeResponse("{broken"))
        adapter = Esp32HttpDeviceAdapter(
            {"host": "192.0.2.10", "port": 80, "timeout_seconds": 1},
            opener=opener,
        )

        result = adapter.execute_action(self.device, "turn_on")

        self.assertFalse(result["success"])
        self.assertEqual(result["code"], "DEVICE_CONTROLLER_ERROR")


class DeviceControlAdapterIntegrationTestCase(unittest.TestCase):
    def _service(self, opener, allow_simulation=True):
        repository = MockRepository()
        repository.devices[2]["allow_simulation_when_offline"] = allow_simulation
        resolver = DeviceAdapterResolver(adapter_config(), esp32_opener=opener)
        return repository, DeviceControlService(repository, resolver)

    def test_offline_simulation_allowed(self):
        def offline_opener(_request, timeout):
            raise URLError("offline")

        repository, service = self._service(offline_opener, True)
        result, error = service.execute_action("fan", "turn_off", "device_page")

        self.assertIsNone(error)
        self.assertTrue(result["simulated"])
        self.assertEqual(result["adapter"], "esp32_http")
        self.assertEqual(result["controller_status"], "offline")
        history = repository.list_control_history()[0]
        self.assertTrue(history["simulated"])
        self.assertEqual(history["controller_status"], "offline")

    def test_offline_simulation_disabled(self):
        def offline_opener(_request, timeout):
            raise URLError("offline")

        repository, service = self._service(offline_opener, False)
        result, error = service.execute_action("fan", "turn_off", "device_page")

        self.assertIsNone(result)
        self.assertEqual(error["code"], "DEVICE_CONTROLLER_OFFLINE")
        history = repository.list_control_history()[0]
        self.assertEqual(history["result"], "failed")
        self.assertEqual(history["error_code"], "DEVICE_CONTROLLER_OFFLINE")

    def test_real_control_writes_simulated_false(self):
        opener = SequenceOpener(
            FakeResponse('{"success": true}'),
            FakeResponse('{"success": true, "state": "off"}'),
        )
        repository, service = self._service(opener)
        result, error = service.execute_action("fan", "turn_off", "dashboard")

        self.assertIsNone(error)
        self.assertFalse(result["simulated"])
        history = repository.list_control_history()[0]
        self.assertFalse(history["simulated"])
        self.assertEqual(history["adapter_type"], "esp32_http")
        self.assertEqual(history["controller_status"], "online")

    def test_controller_failure_writes_history(self):
        opener = SequenceOpener(
            FakeResponse('{"success": true}'),
            FakeResponse('{"success": false}'),
        )
        repository, service = self._service(opener)
        result, error = service.execute_action("fan", "turn_on", "dashboard")

        self.assertIsNone(result)
        self.assertEqual(error["code"], "DEVICE_CONTROLLER_ERROR")
        history = repository.list_control_history()[0]
        self.assertEqual(history["result"], "failed")
        self.assertEqual(history["error_code"], "DEVICE_CONTROLLER_ERROR")


if __name__ == "__main__":
    unittest.main()
