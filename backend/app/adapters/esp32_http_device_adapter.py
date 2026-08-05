from datetime import datetime, timezone
import json
import socket
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.adapters.device_adapter import DeviceAdapter


def utc_timestamp():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class Esp32HttpDeviceAdapter(DeviceAdapter):
    adapter_type = "esp32_http"

    def __init__(self, defaults, opener=None, cache_seconds=10):
        self.defaults = defaults
        self.opener = opener or urlopen
        self.cache_seconds = cache_seconds
        self.status_cache = {}

    def health_check(self, device, force=False):
        configuration = self._configuration(device)
        cache_key = self._cache_key(configuration)
        cached = self.status_cache.get(cache_key)
        if cached and not force and time.monotonic() - cached["cached_at"] < self.cache_seconds:
            return cached["result"].copy()

        result = self._send_request(
            device,
            configuration["status_path"],
            configuration,
            expected_state=None,
            method="GET",
        )
        health = {
            "status": result["controller_status"],
            "online": result["controller_status"] == "online",
            "last_checked": result["last_checked"],
            "response_time_ms": result.get("response_time_ms"),
        }
        if not result["success"]:
            health["error_code"] = result["code"]
        self.status_cache[cache_key] = {
            "cached_at": time.monotonic(),
            "result": health,
        }
        return health.copy()

    def execute_action(self, device, action):
        configuration = self._configuration(device)
        health = self.health_check(device, force=True)
        if not health["online"]:
            return {
                "success": False,
                "code": health.get("error_code", "DEVICE_CONTROLLER_OFFLINE"),
                "message": self._error_message(health.get("error_code")),
                "controller_status": health["status"],
                "simulated": False,
                "adapter": self.adapter_type,
            }
        path = (
            configuration["control_path_on"]
            if action == "turn_on"
            else configuration["control_path_off"]
        )
        return self._send_request(
            device,
            path,
            configuration,
            expected_state="on" if action == "turn_on" else "off",
        )

    def get_status(self, device):
        configuration = self._configuration(device)
        cached = self.status_cache.get(self._cache_key(configuration))
        if not cached:
            return {
                "status": "unknown",
                "online": False,
                "last_checked": None,
                "response_time_ms": None,
            }
        return cached["result"].copy()

    def _configuration(self, device):
        return {
            "host": device.get("controller_host") or self.defaults["host"],
            "port": int(device.get("controller_port") or self.defaults["port"]),
            "control_path_on": device.get("control_path_on") or "/device/on",
            "control_path_off": device.get("control_path_off") or "/device/off",
            "status_path": device.get("status_path") or "/health",
            "timeout_seconds": float(
                device.get("timeout_seconds") or self.defaults["timeout_seconds"]
            ),
            "http_method": (
                device.get("controller_http_method") or "GET"
            ).upper(),
        }

    def _cache_key(self, configuration):
        return (
            configuration["host"],
            configuration["port"],
            configuration["status_path"],
        )

    def _send_request(
        self, device, path, configuration, expected_state, method=None,
    ):
        started_at = time.monotonic()
        try:
            url = self._build_url(configuration["host"], configuration["port"], path)
            body = None
            headers = {"Accept": "application/json, text/plain"}
            request_method = method or configuration["http_method"]
            if request_method == "POST":
                body = json.dumps({
                    "device_id": device["device_id"],
                    "action": "turn_on" if expected_state == "on" else "turn_off",
                }).encode("utf-8")
                headers["Content-Type"] = "application/json"
            request = Request(
                url,
                data=body,
                headers=headers,
                method=request_method,
            )
            with self.opener(request, timeout=configuration["timeout_seconds"]) as response:
                payload = response.read().decode("utf-8", errors="replace").strip()
                status_code = getattr(response, "status", 200)
            if not 200 <= status_code < 300:
                return self._failure(
                    "DEVICE_CONTROLLER_ERROR",
                    "ESP32 控制器回傳錯誤狀態。",
                    "online",
                    started_at,
                )
            return self._parse_success(payload, expected_state, started_at)
        except (socket.timeout, TimeoutError):
            return self._failure(
                "DEVICE_CONTROLLER_TIMEOUT",
                "ESP32 控制器回應逾時。",
                "offline",
                started_at,
            )
        except HTTPError:
            return self._failure(
                "DEVICE_CONTROLLER_ERROR",
                "ESP32 控制器回傳 HTTP 錯誤。",
                "online",
                started_at,
            )
        except URLError as error:
            if isinstance(error.reason, (socket.timeout, TimeoutError)):
                return self._failure(
                    "DEVICE_CONTROLLER_TIMEOUT",
                    "ESP32 控制器回應逾時。",
                    "offline",
                    started_at,
                )
            return self._failure(
                "DEVICE_CONTROLLER_OFFLINE",
                "ESP32 控制器無法連線。",
                "offline",
                started_at,
            )
        except (OSError, ValueError):
            return self._failure(
                "DEVICE_CONTROLLER_ERROR",
                "ESP32 控制器設定或回應無效。",
                "unknown",
                started_at,
            )

    def _parse_success(self, payload, expected_state, started_at):
        if not payload:
            return self._success(expected_state, started_at)
        if payload.startswith(("{", "[")):
            try:
                parsed = json.loads(payload)
            except json.JSONDecodeError:
                return self._failure(
                    "DEVICE_CONTROLLER_ERROR",
                    "ESP32 控制器回傳無效 JSON。",
                    "online",
                    started_at,
                )
            if isinstance(parsed, dict) and parsed.get("success") is False:
                return self._failure(
                    "DEVICE_CONTROLLER_ERROR",
                    "ESP32 控制器回報控制失敗。",
                    "online",
                    started_at,
                )
            state = parsed.get("state", expected_state) if isinstance(parsed, dict) else expected_state
            return self._success(state, started_at)
        lowered = payload.lower()
        if "error" in lowered or "fail" in lowered:
            return self._failure(
                "DEVICE_CONTROLLER_ERROR",
                "ESP32 控制器回報控制失敗。",
                "online",
                started_at,
            )
        state = lowered if lowered in {"on", "off"} else expected_state
        return self._success(state, started_at)

    def _success(self, state, started_at):
        return {
            "success": True,
            "state": state,
            "message": "ESP32 控制成功。",
            "controller_status": "online",
            "simulated": False,
            "adapter": self.adapter_type,
            "last_checked": utc_timestamp(),
            "response_time_ms": self._elapsed_ms(started_at),
        }

    def _failure(self, code, message, status, started_at):
        return {
            "success": False,
            "code": code,
            "message": message,
            "controller_status": status,
            "simulated": False,
            "adapter": self.adapter_type,
            "last_checked": utc_timestamp(),
            "response_time_ms": self._elapsed_ms(started_at),
        }

    def _elapsed_ms(self, started_at):
        return round((time.monotonic() - started_at) * 1000, 2)

    def _build_url(self, host, port, path):
        if not host or any(character in host for character in "/?#@"):
            raise ValueError("Invalid controller host")
        if not path.startswith("/") or path.startswith("//"):
            raise ValueError("Invalid controller path")
        return f"http://{host}:{port}{path}"

    def _error_message(self, code):
        messages = {
            "DEVICE_CONTROLLER_TIMEOUT": "ESP32 控制器回應逾時。",
            "DEVICE_CONTROLLER_ERROR": "ESP32 控制器回傳錯誤。",
        }
        return messages.get(code, "ESP32 控制器無法連線。")
