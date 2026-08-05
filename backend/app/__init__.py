import os

from flask import Flask
from flask_cors import CORS

from app.config import AppConfig
from app.routes import register_blueprints
from app.services.service_container import ServiceContainer
from app.utils.responses import error_response


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(AppConfig)
    if test_config:
        app.config.update(test_config)
        if test_config.get("TESTING") and "ESP32_GATEWAY_HOST" not in test_config:
            app.config["ESP32_GATEWAY_HOST"] = ""

    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    app.extensions["services"] = ServiceContainer(app.config)
    register_blueprints(app)
    should_start_scheduler = (
        app.config["START_BACKGROUND_SCHEDULERS"]
        and
        not app.config.get("TESTING", False)
        and (
            not app.config["DEBUG"]
            or os.environ.get("WERKZEUG_RUN_MAIN") == "true"
        )
    )
    if should_start_scheduler:
        app.extensions["services"].automation_scheduler.start()
        app.extensions["services"].autonomous_scheduler.start()

    @app.errorhandler(404)
    def not_found(_error):
        return error_response("找不到指定資源。", "RESOURCE_NOT_FOUND", 404)

    @app.errorhandler(Exception)
    def unexpected_error(error):
        app.logger.exception(error)
        return error_response("伺服器發生未預期錯誤。", "INTERNAL_ERROR", 500)

    return app
