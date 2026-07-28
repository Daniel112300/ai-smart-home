from flask import Blueprint, current_app, request

from app.services.settings_service import SettingsValidationError
from app.utils.responses import error_response, success_response


settings_blueprint = Blueprint("settings", __name__)


def services():
    return current_app.extensions["services"]


@settings_blueprint.get("/settings")
def get_settings():
    return success_response(services().repository.get_settings())


@settings_blueprint.patch("/settings")
def update_settings():
    settings = services().repository.update_settings(request.get_json(silent=True) or {})
    return success_response(settings, "設定已更新。")


@settings_blueprint.get("/settings/energy")
def get_energy_settings():
    return success_response(services().settings_service.energy())


@settings_blueprint.put("/settings/energy")
def update_energy_settings():
    try:
        return success_response(services().settings_service.update_energy(
            request.get_json(silent=True) or {}
        ), "Energy Settings 已更新。")
    except (SettingsValidationError, TypeError, ValueError) as error:
        return error_response(str(error), "INVALID_ENERGY_SETTINGS", 422)


@settings_blueprint.get("/settings/comfort")
def get_comfort_settings():
    return success_response(services().settings_service.comfort())


@settings_blueprint.put("/settings/comfort")
def update_comfort_settings():
    try:
        return success_response(services().settings_service.update_comfort(
            request.get_json(silent=True) or {}
        ), "Comfort Settings 已更新。")
    except (SettingsValidationError, TypeError, ValueError) as error:
        return error_response(str(error), "INVALID_COMFORT_SETTINGS", 422)
