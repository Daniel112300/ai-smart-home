from app.adapters.device_adapter_resolver import DeviceAdapterResolver
from app.clients.mock_esp_claw_client import MockEspClawClient
from app.clients.esp32_hardware_client import Esp32HardwareClient
from app.clients.mock_esp32_hardware_client import MockEsp32HardwareClient
from app.repositories.mock_repository import MockRepository
from app.repositories.mysql_repository import MySqlRepository
from app.services.ai_chat_service import AIAgentService
from app.services.ai_context_sanitizer import AIContextSanitizer
from app.services.confirmation_service import ConfirmationService
from app.services.conversation_service import ConversationService
from app.services.tool_argument_validator import ToolArgumentValidator
from app.services.tool_registry_service import ToolRegistryService
from app.services.automation_service import AutomationService
from app.services.automation_engine import AutomationEngine
from app.services.automation_scheduler import AutomationScheduler
from app.services.condition_evaluator import ConditionEvaluator
from app.services.device_control_service import DeviceControlService
from app.services.device_provisioning_service import DeviceProvisioningService
from app.services.device_registry_service import DeviceRegistryService
from app.services.port_validation_service import PortValidationService
from app.services.sensor_service import SensorService
from app.services.system_health_service import SystemHealthService
from app.providers.ai.mock import MockAiProvider
from app.providers.ai.openai import OpenAiProvider
from app.providers.calendar.mock import MockCalendarProvider
from app.providers.calendar.google import GoogleCalendarProvider
from app.providers.speech.mock import MockSpeechProvider
from app.providers.weather.mock import MockWeatherProvider
from app.providers.weather.real import RealWeatherProvider
from app.services.calendar_service import CalendarService
from app.services.budget_service import BudgetService
from app.services.comfort_analyzer_service import ComfortAnalyzerService
from app.services.context_builder_service import ContextBuilderService
from app.services.decision_engine_service import DecisionEngineService
from app.services.energy_estimator_service import EnergyEstimatorService
from app.services.environment_analyzer_service import EnvironmentAnalyzerService
from app.services.presence_analyzer_service import PresenceAnalyzerService
from app.services.schedule_analyzer_service import ScheduleAnalyzerService
from app.services.weather_analyzer_service import WeatherAnalyzerService
from app.services.settings_service import SettingsService
from app.services.auth_service import AuthService
from app.services.provider_status_service import ProviderStatusService
from app.providers.hardware.mock import MockHardwareProvider
from app.providers.hardware.esp32_http import Esp32HttpHardwareProvider
from app.providers.speech.openai import OpenAiSpeechProvider
from app.services.hardware_sensor_sync_service import HardwareSensorSyncService
from app.services.voice_service import VoiceService
from app.services.autonomous_event_detector import AutonomousEventDetector
from app.services.autonomous_policy_service import AutonomousPolicyService
from app.services.autonomous_agent_service import AutonomousAgentService
from app.services.autonomous_scheduler import AutonomousScheduler
from app.services.demo_scenario_service import DemoScenarioService


class ServiceContainer:
    def __init__(self, config):
        use_mock = config["USE_MOCK_REPOSITORY"]
        self.repository = MockRepository() if use_mock else MySqlRepository(config)
        self.adapter_resolver = DeviceAdapterResolver(
            config,
            esp32_opener=config.get("ESP32_HTTP_OPENER"),
        )
        demo_mode = config["DEMO_MODE"]
        self.hardware_provider = (
            MockHardwareProvider(config.get("HARDWARE_MOCK_SCENARIO", "normal"))
            if demo_mode or config["HARDWARE_PROVIDER"] == "mock"
            else Esp32HttpHardwareProvider(
                config, opener=config.get("HARDWARE_HTTP_OPENER")
            )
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
            self.hardware_provider,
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
        self.condition_evaluator = ConditionEvaluator()
        self.automations = AutomationService(
            self.repository,
            self.condition_evaluator,
            config["AUTOMATION_DEFAULT_COOLDOWN_SECONDS"],
        )
        self.automation_engine = AutomationEngine(
            self.repository,
            self.sensors,
            self.devices,
            self.device_registry,
            self.condition_evaluator,
            config,
        )
        self.automations.bind_engine(self.automation_engine)
        self.automation_scheduler = AutomationScheduler(
            self.automation_engine,
            config["APP_TIMEZONE"],
        )
        self.mock_ai_provider = MockAiProvider()
        self.ai_provider = (
            OpenAiProvider(config, client=config.get("OPENAI_CLIENT"))
            if not demo_mode and config["AI_PROVIDER"] == "openai"
            else self.mock_ai_provider
        )
        self.calendar_provider = (
            GoogleCalendarProvider(
                self.repository, config, config["APP_TIMEZONE"],
                service_builder=config.get("GOOGLE_CALENDAR_SERVICE_BUILDER"),
            )
            if not demo_mode and config["CALENDAR_PROVIDER"] == "google"
            else MockCalendarProvider()
        )
        self.weather_provider = (
            RealWeatherProvider(config, opener=config.get("WEATHER_HTTP_OPENER"))
            if not demo_mode and config["WEATHER_PROVIDER"] == "real"
            else MockWeatherProvider()
        )
        self.speech_provider = (
            OpenAiSpeechProvider(config, client=config.get("OPENAI_SPEECH_CLIENT"))
            if not demo_mode and config["SPEECH_PROVIDER"] == "openai"
            else MockSpeechProvider()
        )
        self.budget = BudgetService(self.repository)
        self.settings_service = SettingsService(self.repository)
        self.auth = AuthService(self.repository)
        self.energy_estimator = EnergyEstimatorService(self.repository)
        self.environment_analyzer = EnvironmentAnalyzerService(self.sensors)
        self.presence_analyzer = PresenceAnalyzerService(self.sensors)
        self.comfort_analyzer = ComfortAnalyzerService(self.repository)
        self.schedule_analyzer = ScheduleAnalyzerService(
            self.repository, self.calendar_provider
        )
        self.weather_analyzer = WeatherAnalyzerService(
            self.repository, self.weather_provider
        )
        self.calendar = CalendarService(
            self.repository, self.calendar_provider, config
        )
        self.provider_status = ProviderStatusService(
            self.ai_provider, self.calendar_provider, self.weather_provider,
            self.hardware_provider, self.speech_provider,
        )
        self.context_builder = ContextBuilderService(
            self.repository,
            self.budget,
            self.energy_estimator,
            self.environment_analyzer,
            self.presence_analyzer,
            self.comfort_analyzer,
            self.schedule_analyzer,
            self.weather_analyzer,
            self.devices,
            self.automations,
        )
        self.decision_engine = DecisionEngineService(
            self.repository, self.context_builder, self.ai_provider
        )
        self.conversations = ConversationService(self.repository)
        self.ai_context_sanitizer = AIContextSanitizer()
        self.tool_registry = ToolRegistryService(
            self.context_builder, self.devices, self.automations
        )
        self.tool_validator = ToolArgumentValidator()
        self.confirmations = ConfirmationService(
            self.repository, self.tool_registry,
            config["AI_ACTION_EXPIRY_SECONDS"],
        )
        self.ai_chat = AIAgentService(
            self.ai_provider, self.mock_ai_provider,
            config["AI_FALLBACK_TO_MOCK"], self.conversations,
            self.context_builder, self.ai_context_sanitizer,
            self.tool_registry, self.tool_validator, self.confirmations,
            config["AI_MAX_TOOL_CALLS"],
        )
        self.hardware_sensor_sync = HardwareSensorSyncService(
            self.hardware_provider, self.sensors, self.repository
        )
        self.demo = DemoScenarioService(
            demo_mode, self.hardware_provider, self.hardware_sensor_sync
        )
        self.voice = VoiceService(
            self.speech_provider, self.ai_chat, self.repository, config
        )
        self.autonomous_detector = AutonomousEventDetector()
        self.autonomous_policy = AutonomousPolicyService(self.repository)
        self.autonomous = AutonomousAgentService(
            self.repository, self.context_builder, self.autonomous_detector,
            self.autonomous_policy, self.devices, config,
        )
        self.autonomous_scheduler = AutonomousScheduler(
            self.autonomous, config["APP_TIMEZONE"]
        )
        self.health = SystemHealthService(
            self.repository,
            self.devices,
            self.sensors,
            self.automation_engine,
            use_mock,
            provider_status=self.provider_status,
            autonomous=self.autonomous,
            autonomous_scheduler=self.autonomous_scheduler,
            demo_mode=demo_mode,
        )
