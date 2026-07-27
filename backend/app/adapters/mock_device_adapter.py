from datetime import datetime, timezone

from app.adapters.device_adapter import DeviceAdapter


def utc_timestamp():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class MockDeviceAdapter(DeviceAdapter):
    adapter_type = "mock"

    def health_check(self, device, force=False):
        return {
            "status": "mock",
            "online": True,
            "last_checked": utc_timestamp(),
            "response_time_ms": 0,
        }

    def execute_action(self, device, action):
        if action not in device["capabilities"]:
            return {
                "success": False,
                "code": "ACTION_UNSUPPORTED",
                "message": "Device 不支援此 Action。",
                "controller_status": "mock",
                "simulated": True,
            }
        return {
            "success": True,
            "state": "on" if action == "turn_on" else "off",
            "message": "Mock Device 控制成功。",
            "controller_status": "mock",
            "simulated": True,
            "adapter": self.adapter_type,
        }

    def get_status(self, device):
        return self.health_check(device)
