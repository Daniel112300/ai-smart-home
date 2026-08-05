from abc import ABC, abstractmethod
from datetime import datetime, timezone
import json
import socket
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class HardwareClientError(Exception):
    def __init__(self, code, message, status="unknown", response_time_ms=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.response_time_ms = response_time_ms


class Esp32HardwareClientBase(ABC):
    @abstractmethod
    def get_status(self, controller):
        raise NotImplementedError

    @abstractmethod
    def get_sensor_readings(self, controller):
        raise NotImplementedError

    @abstractmethod
    def get_single_sensor(self, controller, sensor_key):
        raise NotImplementedError

    @abstractmethod
    def health_check(self, controller):
        raise NotImplementedError


class Esp32HardwareClient(Esp32HardwareClientBase):
    mode = "esp32"

    def __init__(self, opener=None):
        self.opener = opener or urlopen

    def get_status(self, controller):
        payload = self._get(
            controller,
            controller.get("health_path", controller["status_path"]),
        )
        return self._normalize_gateway_health(payload, controller)

    def get_sensor_readings(self, controller):
        payload = self._get(controller, controller["readings_path"])
        return self._normalize_gateway_sensors(payload, controller)

    def get_single_sensor(self, controller, sensor_key):
        path = f"{controller['readings_path'].rstrip('/')}/{sensor_key}"
        return self._get(controller, path)

    def health_check(self, controller):
        try:
            payload = self.get_status(controller)
            return {
                "status": "online",
                "online": True,
                "payload": payload,
                "response_time_ms": payload.get("_response_time_ms"),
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

    @staticmethod
    def _normalize_gateway_health(payload, controller):
        data = Esp32HardwareClient._response_data(payload)
        device_id = data.get("device_id")
        if not device_id:
            raise HardwareClientError(
                "INVALID_SENSOR_PAYLOAD",
                "ESP32 Gateway health response is missing device_id.",
                "online",
                payload.get("_response_time_ms"),
            )
        return {
            "success": True,
            "controller_id": device_id or controller["controller_id"],
            "firmware_version": data.get("firmware_version"),
            "uptime_seconds": data.get("uptime_seconds"),
            "wifi_rssi": data.get("wifi_rssi"),
            "free_heap": data.get("free_heap"),
            "timestamp": utc_now(),
            "gateway_status": data.get("status", "online"),
            "ip_address": data.get("ip_address"),
            "_response_time_ms": payload.get("_response_time_ms"),
        }

    @staticmethod
    def _normalize_gateway_sensors(payload, controller):
        data = Esp32HardwareClient._response_data(payload)
        required = {"presence", "sensor_valid", "measured_at_ms"}
        if not required.issubset(data) or not isinstance(data["presence"], bool):
            raise HardwareClientError(
                "INVALID_SENSOR_PAYLOAD",
                "ESP32 Gateway sensor response is incomplete.",
                "online",
                payload.get("_response_time_ms"),
            )
        sensor_valid = data["sensor_valid"] is True
        measured_at_ms = data["measured_at_ms"]

        def reading(sensor_key, capability, value, unit, valid=True):
            return {
                "sensor_key": sensor_key,
                "capability": capability,
                "value": value,
                "unit": unit,
                "quality": "good" if valid else "invalid",
                "sensor_valid": sensor_valid,
                "measured_at_ms": measured_at_ms,
            }

        readings = [
            reading(
                "room_temperature",
                "temperature_sensor",
                data.get("temperature") if sensor_valid else None,
                "celsius",
                sensor_valid and isinstance(data.get("temperature"), (int, float)),
            ),
            reading(
                "room_humidity",
                "humidity_sensor",
                data.get("humidity") if sensor_valid else None,
                "percent",
                sensor_valid and isinstance(data.get("humidity"), (int, float)),
            ),
            reading(
                "room_presence",
                "presence_sensor",
                data["presence"],
                "boolean",
            ),
        ]
        return {
            "success": True,
            "controller_id": controller["controller_id"],
            "readings": readings,
            "timestamp": utc_now(),
            "sensor_valid": sensor_valid,
            "measured_at_ms": measured_at_ms,
            "_response_time_ms": payload.get("_response_time_ms"),
        }

    @staticmethod
    def _response_data(payload):
        if payload.get("success") is not True or not isinstance(payload.get("data"), dict):
            raise HardwareClientError(
                "INVALID_SENSOR_PAYLOAD",
                "ESP32 Gateway response must contain a successful data object.",
                "online",
                payload.get("_response_time_ms"),
            )
        return payload["data"]

    def _get(self, controller, path):
        started = time.monotonic()
        try:
            url = self._url(controller, path)
            request = Request(url, headers={"Accept": "application/json"}, method="GET")
            with self.opener(request, timeout=controller["timeout_seconds"]) as response:
                status_code = getattr(response, "status", 200)
                body = response.read().decode("utf-8", errors="replace").strip()
            elapsed = self._elapsed(started)
            if not 200 <= status_code < 300:
                raise HardwareClientError(
                    "SENSOR_CONTROLLER_ERROR",
                    "ESP32 Sensor Controller 回傳 HTTP 錯誤。",
                    "online",
                    elapsed,
                )
            if not body:
                raise HardwareClientError(
                    "INVALID_SENSOR_PAYLOAD",
                    "ESP32 Sensor Controller 回傳空內容。",
                    "online",
                    elapsed,
                )
            try:
                payload = json.loads(body)
            except json.JSONDecodeError as error:
                raise HardwareClientError(
                    "INVALID_SENSOR_PAYLOAD",
                    "ESP32 Sensor Controller 回傳無效 JSON。",
                    "online",
                    elapsed,
                ) from error
            if not isinstance(payload, dict):
                raise HardwareClientError(
                    "INVALID_SENSOR_PAYLOAD",
                    "ESP32 Sensor payload 必須是 JSON Object。",
                    "online",
                    elapsed,
                )
            payload["_response_time_ms"] = elapsed
            return payload
        except (socket.timeout, TimeoutError) as error:
            raise HardwareClientError(
                "SENSOR_CONTROLLER_TIMEOUT",
                "ESP32 Sensor Controller 回應逾時。",
                "offline",
                self._elapsed(started),
            ) from error
        except HTTPError as error:
            raise HardwareClientError(
                "SENSOR_CONTROLLER_ERROR",
                "ESP32 Sensor Controller 回傳 HTTP 錯誤。",
                "online",
                self._elapsed(started),
            ) from error
        except URLError as error:
            if isinstance(error.reason, (socket.timeout, TimeoutError)):
                code = "SENSOR_CONTROLLER_TIMEOUT"
                message = "ESP32 Sensor Controller 回應逾時。"
            else:
                code = "SENSOR_CONTROLLER_OFFLINE"
                message = "ESP32 Sensor Controller 無法連線。"
            raise HardwareClientError(
                code, message, "offline", self._elapsed(started)
            ) from error
        except OSError as error:
            raise HardwareClientError(
                "SENSOR_CONTROLLER_OFFLINE",
                "ESP32 Sensor Controller 無法連線。",
                "offline",
                self._elapsed(started),
            ) from error

    @staticmethod
    def _url(controller, path):
        host = controller["host"]
        if not host or any(character in host for character in "/?#@"):
            raise HardwareClientError(
                "SENSOR_CONTROLLER_ERROR", "Sensor Controller host 無效。"
            )
        if not path.startswith("/") or path.startswith("//"):
            raise HardwareClientError(
                "SENSOR_CONTROLLER_ERROR", "Sensor Controller path 無效。"
            )
        return f"http://{host}:{controller['port']}{path}"

    @staticmethod
    def _elapsed(started):
        return round((time.monotonic() - started) * 1000, 2)
