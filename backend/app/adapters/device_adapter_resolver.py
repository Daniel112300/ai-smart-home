from app.adapters.esp32_http_device_adapter import Esp32HttpDeviceAdapter
from app.adapters.mock_device_adapter import MockDeviceAdapter


class DeviceAdapterResolver:
    def __init__(self, config, esp32_opener=None):
        self.default_adapter_type = config["DEVICE_ADAPTER_DEFAULT"]
        self.default_allow_simulation = config[
            "ESP32_ALLOW_SIMULATION_WHEN_OFFLINE"
        ]
        self.mock_adapter = MockDeviceAdapter()
        self.esp32_adapter = Esp32HttpDeviceAdapter(
            {
                "host": config["ESP32_GATEWAY_HOST"],
                "port": config["ESP32_GATEWAY_PORT"],
                "timeout_seconds": config["ESP32_REQUEST_TIMEOUT_SECONDS"],
            },
            opener=esp32_opener,
        )

    def resolve(self, device):
        adapter_type = device.get("adapter_type") or self.default_adapter_type
        if adapter_type == "esp32_http":
            return self.esp32_adapter
        return self.mock_adapter

    def status(self, device, force=False):
        adapter = self.resolve(device)
        return adapter.health_check(device, force=force) if force else adapter.get_status(device)

    def simulation_allowed(self, device):
        configured = device.get("allow_simulation_when_offline")
        if configured is None:
            return self.default_allow_simulation
        return bool(configured)
