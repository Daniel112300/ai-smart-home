import json
import socket
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from app.providers.hardware.base import BaseHardwareProvider, HardwareProviderError


class Esp32HttpHardwareProvider(BaseHardwareProvider):
    name = "esp32_http"

    def __init__(self, config, opener=None):
        self.base_url = config["ESP32_BASE_URL"]
        self.token = config["ESP32_API_TOKEN"]
        self.timeout = config["ESP32_TIMEOUT_SECONDS"]
        self.opener = opener or urlopen

    def health_check(self):
        if not self.base_url:
            return {"provider": self.name, "status": "Disconnected", "connected": False}
        try:
            self._request("GET", "/health")
            return {"provider": self.name, "status": "Connected", "connected": True}
        except HardwareProviderError:
            return {"provider": self.name, "status": "Disconnected", "connected": False}

    def get_status(self):
        return self._request("GET", "/status")

    def get_sensors(self):
        return self._request("GET", "/sensors")

    def execute_device_action(self, device_key, action, parameters=None):
        parameters = self.validate_parameters(parameters)
        if device_key not in {
            "air_conditioner", "fan", "living_room_light", "bedroom_light",
        }:
            raise HardwareProviderError("DEVICE_UNAVAILABLE", "Device 不在硬體白名單。")
        if action not in {"turn_on", "turn_off"}:
            raise HardwareProviderError("ACTION_UNSUPPORTED", "Action 不在硬體白名單。")
        return self._request(
            "POST",
            f"/devices/{quote(device_key, safe='')}/actions",
            {"action": action, "parameters": parameters},
        )

    def _request(self, method, path, payload=None):
        if not self.base_url.startswith(("http://", "https://")):
            raise HardwareProviderError("HARDWARE_UNAVAILABLE", "ESP32 URL 未設定。")
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode()
        request = Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with self.opener(request, timeout=self.timeout) as response:
                body = response.read().decode()
            result = json.loads(body)
        except (HTTPError, URLError, socket.timeout, TimeoutError, OSError) as error:
            raise HardwareProviderError("HARDWARE_OFFLINE", "ESP32 無法連線。") from error
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise HardwareProviderError("INVALID_HARDWARE_RESPONSE", "ESP32 回應無效。") from error
        if not isinstance(result, dict):
            raise HardwareProviderError("INVALID_HARDWARE_RESPONSE", "ESP32 回應無效。")
        if result.get("success") is False:
            raise HardwareProviderError(
                result.get("error_code", "HARDWARE_ERROR"),
                result.get("message", "ESP32 執行失敗。"),
            )
        return result
