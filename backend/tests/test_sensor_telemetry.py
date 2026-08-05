from datetime import datetime, timedelta, timezone
import socket
import unittest
from urllib.error import URLError
import json

from app import create_app
from app.clients.esp32_hardware_client import (
    Esp32HardwareClient,
    HardwareClientError,
)


class FakeResponse:
    def __init__(self, body, status=200):
        self.body = body.encode("utf-8")
        self.status = status

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class SensorTelemetryTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "USE_MOCK_REPOSITORY": True,
            "CORS_ORIGINS": ["http://localhost:5173"],
            "ESP_CLAW_MODE": "mock",
            "SENSOR_HARDWARE_MODE": "mock",
            "SENSOR_CONTROLLER_ID": "smart_box_01",
            "SENSOR_CONTROLLER_HOST": "127.0.0.1",
            "SENSOR_CONTROLLER_PORT": 80,
            "SENSOR_CONTROLLER_STATUS_PATH": "/status",
            "SENSOR_CONTROLLER_READINGS_PATH": "/sensors",
            "SENSOR_REQUEST_TIMEOUT_SECONDS": 3,
            "SENSOR_STALE_AFTER_SECONDS": 60,
            "SENSOR_OFFLINE_AFTER_SECONDS": 180,
            "SENSOR_INGEST_SHARED_SECRET": "",
            "APP_ENV": "development",
        })
        self.client = self.app.test_client()
        self.services = self.app.extensions["services"]

    def timestamp(self, seconds_ago=0):
        return (
            datetime.now(timezone.utc) - timedelta(seconds=seconds_ago)
        ).isoformat().replace("+00:00", "Z")

    def payload(self, readings=None, seconds_ago=0):
        return {
            "success": True,
            "controller_id": "smart_box_01",
            "readings": readings or [
                {
                    "sensor_key": "room_temperature",
                    "capability": "temperature_sensor",
                    "value": 27.2,
                    "unit": "celsius",
                    "quality": "good",
                },
                {
                    "sensor_key": "room_humidity",
                    "capability": "humidity_sensor",
                    "value": 63,
                    "unit": "percent",
                    "quality": "good",
                },
                {
                    "sensor_key": "room_presence",
                    "capability": "presence_sensor",
                    "value": True,
                    "unit": "boolean",
                    "quality": "good",
                },
            ],
            "timestamp": self.timestamp(seconds_ago),
        }

    def ingest(self, payload=None, headers=None):
        return self.client.post(
            "/api/v1/sensors/ingest",
            json=payload or self.payload(),
            headers=headers or {},
        )

    def test_ingests_temperature_humidity_and_presence(self):
        response = self.ingest()
        self.assertEqual(response.status_code, 202)
        readings = response.get_json()["data"]["readings"]
        self.assertEqual(len(readings), 3)
        temperature = next(item for item in readings if item["sensor_key"] == "room_temperature")
        humidity = next(item for item in readings if item["sensor_key"] == "room_humidity")
        presence = next(item for item in readings if item["sensor_key"] == "room_presence")
        self.assertEqual(temperature["value_numeric"], 27.2)
        self.assertEqual(humidity["value_numeric"], 63)
        self.assertTrue(presence["value_boolean"])

    def test_unknown_sensor_is_rejected(self):
        reading = [{
            "sensor_key": "unknown_sensor",
            "capability": "temperature_sensor",
            "value": 20,
            "unit": "celsius",
            "quality": "good",
        }]
        response = self.ingest(self.payload(reading))
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error"]["code"], "UNKNOWN_SENSOR")

    def test_inactive_sensor_is_rejected(self):
        self.services.repository.update_device("room_temperature", {"enabled": False})
        response = self.ingest(self.payload([{
            "sensor_key": "room_temperature",
            "capability": "temperature_sensor",
            "value": 20,
            "unit": "celsius",
            "quality": "good",
        }]))
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()["error"]["code"], "SENSOR_NOT_ACTIVE")

    def test_out_of_range_values_are_invalid(self):
        for sensor_key, capability, value, unit in (
            ("room_temperature", "temperature_sensor", 80, "celsius"),
            ("room_humidity", "humidity_sensor", 120, "percent"),
        ):
            with self.subTest(sensor_key=sensor_key):
                response = self.ingest(self.payload([{
                    "sensor_key": sensor_key,
                    "capability": capability,
                    "value": value,
                    "unit": unit,
                    "quality": "good",
                }]))
                self.assertEqual(response.status_code, 202)
                self.assertEqual(
                    response.get_json()["data"]["readings"][0]["quality"],
                    "invalid",
                )
                latest = self.services.sensors.get_latest_reading(sensor_key)
                self.assertEqual(latest["status"], "invalid")

    def test_duplicate_payload_is_not_inserted_twice(self):
        payload = self.payload()
        headers = {"Idempotency-Key": "batch-001"}
        self.assertEqual(self.ingest(payload, headers).status_code, 202)
        response = self.ingest(payload, headers)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()["error"]["code"], "DUPLICATE_READING")
        self.assertEqual(len(self.services.repository.sensor_telemetry), 3)

    def test_poll_success_updates_controller(self):
        response = self.client.post("/api/v1/sensors/poll")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"]["accepted"], 3)
        controller = self.services.sensors.get_controller_status()
        self.assertEqual(controller["status"], "mock")
        self.assertEqual(controller["firmware_version"], "mock-0.1.0")

    def test_poll_timeout_and_connection_failure(self):
        for scenario, expected in (
            ("timeout", "SENSOR_CONTROLLER_TIMEOUT"),
            ("offline", "SENSOR_CONTROLLER_OFFLINE"),
        ):
            with self.subTest(scenario=scenario):
                self.services.sensor_hardware.set_scenario(scenario)
                response = self.client.post("/api/v1/sensors/poll")
                self.assertIn(response.status_code, {503, 504})
                self.assertEqual(response.get_json()["error"]["code"], expected)
                self.services.sensor_hardware.set_scenario("normal")

    def test_invalid_json_and_connection_error_client(self):
        controller = {
            "controller_id": "smart_box_01",
            "host": "127.0.0.1",
            "port": 80,
            "status_path": "/status",
            "readings_path": "/sensors",
            "timeout_seconds": 1,
        }
        client = Esp32HardwareClient(opener=lambda *_args, **_kwargs: FakeResponse("{bad"))
        with self.assertRaises(HardwareClientError) as invalid:
            client.get_sensor_readings(controller)
        self.assertEqual(invalid.exception.code, "INVALID_SENSOR_PAYLOAD")
        offline = Esp32HardwareClient(
            opener=lambda *_args, **_kwargs: (_ for _ in ()).throw(
                URLError("offline")
            )
        )
        with self.assertRaises(HardwareClientError) as connection:
            offline.get_sensor_readings(controller)
        self.assertEqual(connection.exception.code, "SENSOR_CONTROLLER_OFFLINE")

    def test_client_timeout(self):
        controller = {
            "controller_id": "smart_box_01",
            "host": "127.0.0.1",
            "port": 80,
            "status_path": "/status",
            "readings_path": "/sensors",
            "timeout_seconds": 1,
        }
        client = Esp32HardwareClient(
            opener=lambda *_args, **_kwargs: (_ for _ in ()).throw(
                socket.timeout()
            )
        )
        with self.assertRaises(HardwareClientError) as result:
            client.get_sensor_readings(controller)
        self.assertEqual(result.exception.code, "SENSOR_CONTROLLER_TIMEOUT")

    def test_gateway_health_and_sensor_payload_are_normalized(self):
        def opener(request, **_kwargs):
            if request.full_url.endswith("/health"):
                return FakeResponse(json.dumps({
                    "success": True,
                    "data": {
                        "device_id": "smart_box_01",
                        "status": "online",
                        "uptime_seconds": 120,
                        "wifi_rssi": -48,
                        "ip_address": "192.168.1.177",
                    },
                }))
            return FakeResponse(json.dumps({
                "success": True,
                "data": {
                    "temperature": 27.2,
                    "humidity": 63.0,
                    "presence": True,
                    "sensor_valid": True,
                    "measured_at_ms": 118000,
                },
            }))

        app = self._esp32_app(opener)
        response = app.test_client().get("/api/v1/environment/latest")
        self.assertEqual(response.status_code, 200)
        environment = response.get_json()["data"]
        self.assertEqual(environment["temperature"]["value"], 27.2)
        self.assertEqual(environment["humidity"]["value"], 63.0)
        self.assertTrue(environment["presence"]["value"])
        self.assertEqual(environment["temperature"]["measured_at_ms"], 118000)
        self.assertTrue(environment["temperature"]["sensor_valid"])
        self.assertEqual(environment["source"], "ESP32 Sensor Data")
        self.assertEqual(environment["gateway"]["status"], "online")

    def test_gateway_invalid_sensor_values_are_null_but_presence_updates(self):
        def opener(request, **_kwargs):
            if request.full_url.endswith("/health"):
                return FakeResponse(json.dumps({
                    "success": True,
                    "data": {
                        "device_id": "smart_box_01",
                        "status": "online",
                        "uptime_seconds": 120,
                        "wifi_rssi": -48,
                        "ip_address": "192.168.1.177",
                    },
                }))
            return FakeResponse(json.dumps({
                "success": True,
                "data": {
                    "temperature": None,
                    "humidity": None,
                    "presence": False,
                    "sensor_valid": False,
                    "measured_at_ms": 0,
                },
            }))

        response = self._esp32_app(opener).test_client().get(
            "/api/v1/environment/latest"
        )
        self.assertEqual(response.status_code, 200)
        environment = response.get_json()["data"]
        self.assertIsNone(environment["temperature"]["value"])
        self.assertIsNone(environment["humidity"]["value"])
        self.assertEqual(environment["temperature"]["status"], "invalid")
        self.assertFalse(environment["presence"]["value"])
        self.assertFalse(environment["temperature"]["sensor_valid"])

    def test_gateway_offline_does_not_crash_environment_endpoint(self):
        app = self._esp32_app(
            lambda *_args, **_kwargs: (_ for _ in ()).throw(URLError("offline"))
        )
        response = app.test_client().get("/api/v1/environment/latest")
        self.assertEqual(response.status_code, 200)
        environment = response.get_json()["data"]
        self.assertEqual(environment["environment_status"], "offline")
        self.assertEqual(environment["gateway"]["status"], "offline")
        self.assertEqual(
            environment["refresh_error"]["code"],
            "SENSOR_CONTROLLER_OFFLINE",
        )

    def test_device_mapping_status_and_dashboard_quick_controls(self):
        def opener(request, **_kwargs):
            if request.full_url.endswith("/health"):
                return FakeResponse(json.dumps({
                    "success": True,
                    "data": {
                        "device_id": "smart_box_01", "status": "online",
                        "uptime_seconds": 120, "wifi_rssi": -48,
                        "ip_address": "192.168.1.177",
                    },
                }))
            return FakeResponse(json.dumps({
                "success": True,
                "data": {
                    "temperature": 27.2, "humidity": 63,
                    "presence": True, "sensor_valid": True,
                    "measured_at_ms": 118000,
                },
            }))

        app = self._esp32_app(opener)
        client = app.test_client()
        registry = {
            item["device_id"]: item
            for item in client.get("/api/v1/device-registry").get_json()["data"]
        }
        for device_id in (
            "air_conditioner", "living_room_light", "room_temperature",
            "room_humidity", "room_presence",
        ):
            self.assertEqual(registry[device_id]["connection_status"], "online")
            self.assertTrue(registry[device_id]["hardware_mapped"])
        for device_id in ("bedroom_light", "fan", "relay_device"):
            self.assertEqual(
                registry[device_id]["connection_status"], "not_configured"
            )
            self.assertFalse(registry[device_id]["controllable"])
        self.assertTrue(registry["room_temperature"]["read_only"])
        self.assertEqual(
            registry["room_temperature"]["sensor_reading"]["value"], 27.2
        )
        dashboard = client.get("/api/v1/dashboard").get_json()["data"]
        self.assertEqual(
            {item["device_id"] for item in dashboard["quick_devices"]},
            {"air_conditioner", "living_room_light"},
        )

    def test_missing_readings_is_invalid(self):
        self.services.sensor_hardware.set_scenario("invalid_payload")
        response = self.client.post("/api/v1/sensors/poll")
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.get_json()["error"]["code"], "INVALID_SENSOR_PAYLOAD")

    def test_stale_and_offline_status(self):
        stale = self.ingest(self.payload(seconds_ago=90))
        self.assertEqual(stale.status_code, 202)
        environment = self.client.get("/api/v1/environment/latest").get_json()["data"]
        self.assertEqual(environment["temperature"]["status"], "stale")

        fresh_app = SensorTelemetryTestCase()
        fresh_app.setUp()
        try:
            fresh_app.ingest(fresh_app.payload(seconds_ago=240))
            offline = fresh_app.client.get("/api/v1/environment/latest").get_json()["data"]
            self.assertEqual(offline["temperature"]["status"], "offline")
        finally:
            pass

    def test_latest_environment_and_automation_context(self):
        self.ingest()
        environment = self.client.get("/api/v1/environment/latest").get_json()["data"]
        self.assertEqual(environment["temperature"]["value"], 27.2)
        self.assertEqual(environment["humidity"]["value"], 63)
        self.assertTrue(environment["presence"]["value"])
        self.assertEqual(environment["environment_status"], "online")
        context = self.services.sensors.get_automation_context()
        self.assertEqual(context["temperature"], 27.2)

    def test_automation_context_excludes_stale(self):
        self.ingest(self.payload(seconds_ago=90))
        context = self.services.sensors.get_automation_context()
        self.assertIsNone(context["temperature"])
        self.assertIsNone(context["humidity"])
        self.assertIsNone(context["presence"])

    def test_sensor_history_and_timestamp_timezone(self):
        self.ingest()
        response = self.client.get(
            "/api/v1/sensors/room_temperature/history?quality=good&source=esp32_push"
        )
        self.assertEqual(response.status_code, 200)
        history = response.get_json()["data"]
        self.assertEqual(len(history), 1)
        self.assertTrue(history[0]["measured_at"].endswith("Z"))
        self.assertTrue(history[0]["received_at"].endswith("Z"))

    def test_push_shared_secret(self):
        app = create_app({
            "TESTING": True,
            "USE_MOCK_REPOSITORY": True,
            "CORS_ORIGINS": ["http://localhost:5173"],
            "ESP_CLAW_MODE": "mock",
            "SENSOR_HARDWARE_MODE": "mock",
            "SENSOR_CONTROLLER_ID": "smart_box_01",
            "SENSOR_CONTROLLER_HOST": "127.0.0.1",
            "SENSOR_CONTROLLER_PORT": 80,
            "SENSOR_CONTROLLER_STATUS_PATH": "/status",
            "SENSOR_CONTROLLER_READINGS_PATH": "/sensors",
            "SENSOR_REQUEST_TIMEOUT_SECONDS": 3,
            "SENSOR_STALE_AFTER_SECONDS": 60,
            "SENSOR_OFFLINE_AFTER_SECONDS": 180,
            "SENSOR_INGEST_SHARED_SECRET": "test-secret",
            "APP_ENV": "production",
        })
        client = app.test_client()
        denied = client.post("/api/v1/sensors/ingest", json=self.payload())
        self.assertEqual(denied.status_code, 401)
        allowed = client.post(
            "/api/v1/sensors/ingest",
            json=self.payload(),
            headers={"X-Sensor-Secret": "test-secret"},
        )
        self.assertEqual(allowed.status_code, 202)

    @staticmethod
    def _esp32_app(opener):
        return create_app({
            "TESTING": True,
            "USE_MOCK_REPOSITORY": True,
            "CORS_ORIGINS": ["http://localhost:5173"],
            "ESP_CLAW_MODE": "mock",
            "SENSOR_HARDWARE_MODE": "esp32",
            "SENSOR_CONTROLLER_ID": "smart_box_01",
            "SENSOR_CONTROLLER_HOST": "192.168.1.177",
            "SENSOR_CONTROLLER_PORT": 80,
            "SENSOR_CONTROLLER_HEALTH_PATH": "/health",
            "SENSOR_CONTROLLER_STATUS_PATH": "/status",
            "SENSOR_CONTROLLER_READINGS_PATH": "/sensors",
            "SENSOR_REQUEST_TIMEOUT_SECONDS": 3,
            "SENSOR_STALE_AFTER_SECONDS": 60,
            "SENSOR_OFFLINE_AFTER_SECONDS": 180,
            "SENSOR_INGEST_SHARED_SECRET": "",
            "SENSOR_HTTP_OPENER": opener,
            "APP_ENV": "development",
        })


if __name__ == "__main__":
    unittest.main()
