from flask import Blueprint, current_app, request

from app.utils.responses import success_response


settings_blueprint = Blueprint("settings", __name__)


@settings_blueprint.get("/settings")
def get_settings():
    return success_response(current_app.extensions["services"].repository.get_settings())


@settings_blueprint.patch("/settings")
def update_settings():
    body = request.get_json(silent=True) or {}
    settings = current_app.extensions["services"].repository.update_settings(body)
    return success_response(settings, "設定已儲存。")
