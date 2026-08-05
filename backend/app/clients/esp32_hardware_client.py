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
        return self._get(controller, controller["status_path"])

    def get_sensor_readings(self, controller):
        return self._get(controller, controller["readings_path"])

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
