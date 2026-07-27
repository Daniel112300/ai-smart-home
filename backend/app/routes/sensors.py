from flask import Blueprint, current_app

from app.utils.responses import success_response


sensors_blueprint = Blueprint("sensors", __name__)


@sensors_blueprint.get("/sensors")
def list_sensors():
    return success_response(current_app.extensions["services"].sensors.readings())
