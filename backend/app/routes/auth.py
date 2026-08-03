from flask import Blueprint, current_app, request

from app.services.auth_service import AuthError
from app.utils.responses import error_response, success_response


auth_blueprint = Blueprint("auth", __name__)


def services():
    return current_app.extensions["services"]


@auth_blueprint.get("/auth/status")
def status():
    return success_response({"configured": services().auth.is_configured()})


@auth_blueprint.post("/auth/setup")
def setup():
    payload = request.get_json(silent=True) or {}
    try:
        services().auth.setup(payload.get("password"))
        return success_response({"configured": True}, "密碼已設定。")
    except AuthError as error:
        return error_response(str(error), "INVALID_PASSWORD_SETUP", 422)


@auth_blueprint.post("/auth/login")
def login():
    payload = request.get_json(silent=True) or {}
    if services().auth.verify(payload.get("password")):
        return success_response({"authenticated": True}, "登入成功。")
    return error_response("密碼錯誤。", "INVALID_CREDENTIALS", 401)


@auth_blueprint.post("/auth/change-password")
def change_password():
    payload = request.get_json(silent=True) or {}
    try:
        services().auth.change_password(
            payload.get("current_password"),
            payload.get("new_password"),
        )
        return success_response({"changed": True}, "密碼已更新。")
    except AuthError as error:
        return error_response(str(error), "INVALID_PASSWORD_CHANGE", 422)
