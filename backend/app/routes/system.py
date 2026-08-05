from flask import Blueprint, current_app

from app.utils.responses import success_response


system_blueprint = Blueprint("system", __name__)


@system_blueprint.get("/health")
@system_blueprint.get("/system/health")
@system_blueprint.get("/system-status")
def system_status():
    return success_response(current_app.extensions["services"].health.status())
