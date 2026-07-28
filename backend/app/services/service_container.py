from app.adapters.device_adapter_resolver import DeviceAdapterResolver
from app.clients.mock_esp_claw_client import MockEspClawClient
from app.clients.esp32_hardware_client import Esp32HardwareClient
from app.clients.mock_esp32_hardware_client import MockEsp32HardwareClient
from app.repositories.mock_repository import MockRepository
from app.repositories.mysql_repository import MySqlRepository
from app.services.ai_chat_service import AIChatService
from app.services.automation_service import AutomationService
from app.services.device_control_service import DeviceControlService
from app.services.device_provisioning_service import DeviceProvisioningService
from app.services.device_registry_service import DeviceRegistryService
from app.services.port_validation_service import PortValidationService
from app.services.sensor_service import SensorService
from app.services.system_health_service import SystemHealthService


class ServiceContainer:
    def __init__(self, config):
        use_mock = config["USE_MOCK_REPOSITORY"]
        self.repository = MockRepository() if use_mock else MySqlRepository(config)
        self.adapter_resolver = DeviceAdapterResolver(
            config,
            esp32_opener=config.get("ESP32_HTTP_OPENER"),
        )
        self.device_registry = DeviceRegistryService(self.repository)
        self.port_validation = PortValidationService(self.repository)
        if config["ESP_CLAW_MODE"] != "mock":
            raise RuntimeError("目前只支援 ESP_CLAW_MODE=mock。")
        self.esp_claw = MockEspClawClient()
        self.provisioning = DeviceProvisioningService(
            self.repository,
            self.port_validation,
            self.esp_claw,
        )
        self.devices = DeviceControlService(
            self.repository,
            self.adapter_resolver,
            self.device_registry,
        )
        if config["SENSOR_HARDWARE_MODE"] == "mock":
            self.sensor_hardware = MockEsp32HardwareClient(
                config.get("SENSOR_MOCK_SCENARIO", "normal")
            )
        elif config["SENSOR_HARDWARE_MODE"] == "esp32":
            self.sensor_hardware = Esp32HardwareClient(
                opener=config.get("SENSOR_HTTP_OPENER")
            )
        else:
            raise RuntimeError("SENSOR_HARDWARE_MODE 必須是 mock 或 esp32。")
        self.sensors = SensorService(
            self.repository,
            self.sensor_hardware,
            config,
        )
        self.automations = AutomationService(self.repository)
        self.ai_chat = AIChatService(self.devices, self.sensors)
        self.health = SystemHealthService(
            self.repository,
            self.devices,
            self.sensors,
            use_mock,
        )
