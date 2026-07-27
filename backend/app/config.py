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
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
