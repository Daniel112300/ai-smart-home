from app.routes.ai import ai_blueprint
from app.routes.auth import auth_blueprint
from app.routes.automations import automations_blueprint
from app.routes.dashboard import dashboard_blueprint
from app.routes.decision import decision_blueprint
from app.routes.devices import devices_blueprint
from app.routes.history import history_blueprint
from app.routes.registry import registry_blueprint
from app.routes.sensors import sensors_blueprint
from app.routes.settings import settings_blueprint
from app.routes.system import system_blueprint
from app.routes.integrations import integrations_blueprint
from app.routes.hardware import hardware_blueprint
from app.routes.voice import voice_blueprint
from app.routes.autonomous import autonomous_blueprint
from app.routes.demo import demo_blueprint


def register_blueprints(app):
    for blueprint in (
        dashboard_blueprint,
        decision_blueprint,
        devices_blueprint,
        sensors_blueprint,
        automations_blueprint,
        history_blueprint,
        registry_blueprint,
        ai_blueprint,
        auth_blueprint,
        settings_blueprint,
        system_blueprint,
        integrations_blueprint,
        hardware_blueprint,
        voice_blueprint,
        autonomous_blueprint,
        demo_blueprint,
    ):
        app.register_blueprint(blueprint, url_prefix="/api/v1")
