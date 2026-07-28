from app.adapters.device_adapter_resolver import DeviceAdapterResolver
from app.clients.mock_esp_claw_client import MockEspClawClient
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
        self.sensors = SensorService(self.repository)
        self.automations = AutomationService(self.repository)
        self.ai_chat = AIChatService(self.devices, self.sensors)
        self.health = SystemHealthService(
            self.repository,
            self.devices,
            use_mock,
        )
