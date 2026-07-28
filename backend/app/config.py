import os

from dotenv import load_dotenv


load_dotenv()


class AppConfig:
    DEBUG = os.getenv("FLASK_ENV", "development") == "development"
    FLASK_HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    FLASK_PORT = int(os.getenv("FLASK_PORT", "5000"))
    USE_MOCK_REPOSITORY = os.getenv("USE_MOCK_REPOSITORY", "true").lower() == "true"
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_NAME = os.getenv("DB_NAME", "ai_smart_home")
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DEVICE_ADAPTER_DEFAULT = os.getenv("DEVICE_ADAPTER_DEFAULT", "mock")
    ESP32_DEFAULT_HOST = os.getenv("ESP32_DEFAULT_HOST", "192.168.1.100")
    ESP32_DEFAULT_PORT = int(os.getenv("ESP32_DEFAULT_PORT", "80"))
    ESP32_REQUEST_TIMEOUT_SECONDS = float(
        os.getenv("ESP32_REQUEST_TIMEOUT_SECONDS", "3")
    )
    ESP32_ALLOW_SIMULATION_WHEN_OFFLINE = (
        os.getenv("ESP32_ALLOW_SIMULATION_WHEN_OFFLINE", "true").lower() == "true"
    )
    APP_TIMEZONE = os.getenv("APP_TIMEZONE", "Asia/Taipei")
    ESP_CLAW_MODE = os.getenv("ESP_CLAW_MODE", "mock")
    SENSOR_HARDWARE_MODE = os.getenv("SENSOR_HARDWARE_MODE", "mock")
    SENSOR_CONTROLLER_ID = os.getenv("SENSOR_CONTROLLER_ID", "smart_box_01")
    SENSOR_CONTROLLER_HOST = os.getenv("SENSOR_CONTROLLER_HOST", "192.168.1.100")
    SENSOR_CONTROLLER_PORT = int(os.getenv("SENSOR_CONTROLLER_PORT", "80"))
    SENSOR_CONTROLLER_STATUS_PATH = os.getenv(
        "SENSOR_CONTROLLER_STATUS_PATH", "/status"
    )
    SENSOR_CONTROLLER_READINGS_PATH = os.getenv(
        "SENSOR_CONTROLLER_READINGS_PATH", "/sensors"
    )
    SENSOR_REQUEST_TIMEOUT_SECONDS = float(
        os.getenv("SENSOR_REQUEST_TIMEOUT_SECONDS", "3")
    )
    SENSOR_STALE_AFTER_SECONDS = int(os.getenv("SENSOR_STALE_AFTER_SECONDS", "60"))
    SENSOR_OFFLINE_AFTER_SECONDS = int(os.getenv("SENSOR_OFFLINE_AFTER_SECONDS", "180"))
    SENSOR_INGEST_SHARED_SECRET = os.getenv("SENSOR_INGEST_SHARED_SECRET", "")
    APP_ENV = os.getenv("APP_ENV", "development")
    AUTOMATION_ENGINE_ENABLED = (
        os.getenv("AUTOMATION_ENGINE_ENABLED", "true").lower() == "true"
    )
    AUTOMATION_EVALUATION_INTERVAL_SECONDS = int(
        os.getenv("AUTOMATION_EVALUATION_INTERVAL_SECONDS", "15")
    )
    AUTOMATION_SCHEDULE_INTERVAL_SECONDS = int(
        os.getenv("AUTOMATION_SCHEDULE_INTERVAL_SECONDS", "60")
    )
    AUTOMATION_DEFAULT_COOLDOWN_SECONDS = int(
        os.getenv("AUTOMATION_DEFAULT_COOLDOWN_SECONDS", "300")
    )
    AUTOMATION_MAX_ACTIONS_PER_RULE = int(
        os.getenv("AUTOMATION_MAX_ACTIONS_PER_RULE", "10")
    )
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    AI_PROVIDER = os.getenv("AI_PROVIDER", "mock").lower()
    AI_FALLBACK_TO_MOCK = os.getenv("AI_FALLBACK_TO_MOCK", "false").lower() == "true"
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "")
    OPENAI_TIMEOUT_SECONDS = float(os.getenv("OPENAI_TIMEOUT_SECONDS", "30"))
    OPENAI_MAX_OUTPUT_TOKENS = (
        int(os.getenv("OPENAI_MAX_OUTPUT_TOKENS"))
        if os.getenv("OPENAI_MAX_OUTPUT_TOKENS")
        else None
    )
    OPENAI_STORE_RESPONSES = (
        os.getenv("OPENAI_STORE_RESPONSES", "false").lower() == "true"
    )
    AI_MAX_TOOL_CALLS = int(os.getenv("AI_MAX_TOOL_CALLS", "5"))
    AI_ACTION_EXPIRY_SECONDS = int(os.getenv("AI_ACTION_EXPIRY_SECONDS", "600"))
    CALENDAR_PROVIDER = os.getenv("CALENDAR_PROVIDER", "mock").lower()
    GOOGLE_CALENDAR_CLIENT_ID = os.getenv("GOOGLE_CALENDAR_CLIENT_ID", "")
    GOOGLE_CALENDAR_CLIENT_SECRET = os.getenv("GOOGLE_CALENDAR_CLIENT_SECRET", "")
    GOOGLE_CALENDAR_REDIRECT_URI = os.getenv(
        "GOOGLE_CALENDAR_REDIRECT_URI",
        "http://localhost:5000/api/v1/calendar/oauth/callback",
    )
    WEATHER_PROVIDER = os.getenv("WEATHER_PROVIDER", "mock").lower()
    WEATHER_API_URL = os.getenv(
        "WEATHER_API_URL", "https://api.open-meteo.com/v1/forecast"
    )
    WEATHER_LATITUDE = os.getenv("WEATHER_LATITUDE", "")
    WEATHER_LONGITUDE = os.getenv("WEATHER_LONGITUDE", "")
    WEATHER_TIMEOUT_SECONDS = float(os.getenv("WEATHER_TIMEOUT_SECONDS", "10"))
    WEATHER_HEAT_WARNING_CELSIUS = float(
        os.getenv("WEATHER_HEAT_WARNING_CELSIUS", "36")
    )
