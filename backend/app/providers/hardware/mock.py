from datetime import datetime, timezone

from app.providers.hardware.base import BaseHardwareProvider, HardwareProviderError


class MockHardwareProvider(BaseHardwareProvider):
    name = "mock"
    DEVICES = {
        "air_conditioner", "fan", "living_room_light", "bedroom_light",
    }
    ACTIONS = {"turn_on", "turn_off"}

    def __init__(self, scenario="normal"):
        self.scenario = scenario
        self.states = {device: "off" for device in self.DEVICES}

    def health_check(self):
        return {
            "provider": self.name, "status": "Mock", "connected": True,
            "stale": False, "checked_at": self._now(),
        }

    def get_status(self):
        self._available()
        return {
            "provider": self.name, "firmware_version": "mock-1.0.0",
            "devices": dict(self.states), "timestamp": self._now(),
        }

    def get_sensors(self):
        self._available()
        high = self.scenario in {"high_temperature", "heat_warning"}
        empty = self.scenario in {"away", "no_presence"}
        return {
            "temperature": 35.0 if high else 27.2,
            "humidity": 82.0 if self.scenario == "high_humidity" else 63.0,
            "presence": not empty,
            "motion_state": "idle" if empty else "active",
            "last_presence_at": self._now(),
            "demo_scenario": self.scenario,
            "timestamp": self._now(),
        }

    def execute_device_action(self, device_key, action, parameters=None):
        self._available()
        parameters = self.validate_parameters(parameters)
        if device_key not in self.DEVICES:
            raise HardwareProviderError("DEVICE_UNAVAILABLE", "Device 不在硬體白名單。")
        if action not in self.ACTIONS:
            raise HardwareProviderError("ACTION_UNSUPPORTED", "Action 不在硬體白名單。")
        state = "on" if action == "turn_on" else "off"
        self.states[device_key] = state
        return {
            "success": True, "device": device_key, "action": action,
            "state": state, "parameters": parameters,
            "simulated": True, "timestamp": self._now(),
        }

    def _available(self):
        if self.scenario == "offline":
            raise HardwareProviderError("HARDWARE_OFFLINE", "Mock Hardware offline。")

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
