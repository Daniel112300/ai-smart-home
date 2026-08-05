from datetime import datetime, timezone

from app.clients.esp32_hardware_client import (
    Esp32HardwareClientBase,
    HardwareClientError,
)


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class MockEsp32HardwareClient(Esp32HardwareClientBase):
    mode = "mock"

    def __init__(self, scenario="normal"):
        self.scenario = scenario

    def set_scenario(self, scenario):
        self.scenario = scenario

    def get_status(self, controller):
        self._raise_if_unavailable()
        if self.scenario == "invalid_payload":
            return {"success": True}
        return {
            "success": True,
            "controller_id": controller["controller_id"],
            "firmware_version": "mock-0.1.0",
            "uptime_seconds": 12345,
            "wifi_rssi": -55,
            "free_heap": 180000,
            "timestamp": utc_now(),
            "_response_time_ms": 0.1,
        }

    def get_sensor_readings(self, controller):
        self._raise_if_unavailable()
        if self.scenario == "invalid_payload":
            return {"success": True, "controller_id": controller["controller_id"]}
        temperature = 35.0 if self.scenario == "high_temperature" else 27.2
        presence = self.scenario != "no_presence"
        return {
            "success": True,
            "controller_id": controller["controller_id"],
            "readings": [
                self._reading("room_temperature", "temperature_sensor", temperature, "celsius"),
                self._reading("room_humidity", "humidity_sensor", 63, "percent"),
                self._reading("room_presence", "presence_sensor", presence, "boolean"),
            ],
            "timestamp": utc_now(),
            "_response_time_ms": 0.1,
        }

    def get_single_sensor(self, controller, sensor_key):
        payload = self.get_sensor_readings(controller)
        reading = next(
            (item for item in payload["readings"] if item["sensor_key"] == sensor_key),
            None,
        )
        if not reading:
            raise HardwareClientError("UNKNOWN_SENSOR", "找不到指定 Sensor。")
        return {
            "success": True,
            "controller_id": controller["controller_id"],
            "reading": reading,
            "timestamp": payload["timestamp"],
            "_response_time_ms": 0.1,
        }

    def health_check(self, controller):
        try:
            payload = self.get_status(controller)
            return {
                "status": "mock",
                "online": False,
                "payload": payload,
                "response_time_ms": 0.1,
                "last_checked": utc_now(),
            }
        except HardwareClientError as error:
            return {
                "status": error.status,
                "online": False,
                "error_code": error.code,
                "message": error.message,
                "response_time_ms": error.response_time_ms,
                "last_checked": utc_now(),
            }

    def _raise_if_unavailable(self):
        if self.scenario == "offline":
            raise HardwareClientError(
                "SENSOR_CONTROLLER_OFFLINE",
                "Mock Sensor Controller 模擬離線。",
                "offline",
                0.1,
            )
        if self.scenario == "timeout":
            raise HardwareClientError(
                "SENSOR_CONTROLLER_TIMEOUT",
                "Mock Sensor Controller 模擬逾時。",
                "offline",
                3000,
            )

    @staticmethod
    def _reading(sensor_key, capability, value, unit):
        return {
            "sensor_key": sensor_key,
            "capability": capability,
            "value": value,
            "unit": unit,
            "quality": "good",
        }
