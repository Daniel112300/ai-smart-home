from app.adapters.device_adapter_resolver import DeviceAdapterResolver
from app.repositories.mock_repository import MockRepository
from app.repositories.mysql_repository import MySqlRepository
from app.services.ai_chat_service import AIChatService
from app.services.automation_service import AutomationService
from app.services.device_control_service import DeviceControlService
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
        self.devices = DeviceControlService(self.repository, self.adapter_resolver)
        self.sensors = SensorService(self.repository)
        self.automations = AutomationService(self.repository)
        self.ai_chat = AIChatService(self.devices, self.sensors)
        self.health = SystemHealthService(
            self.repository,
            self.devices,
            use_mock,
        )
