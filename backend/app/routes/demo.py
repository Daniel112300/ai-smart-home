from flask import Blueprint, current_app

from app.utils.responses import error_response, success_response


demo_blueprint = Blueprint("demo", __name__)


@demo_blueprint.get("/demo/scenarios")
def scenarios():
    return success_response(current_app.extensions["services"].demo.list())


@demo_blueprint.post("/demo/scenarios/<scenario>")
def activate_scenario(scenario):
    result, error = current_app.extensions["services"].demo.activate(scenario)
    if error:
        return error_response(error["message"], error["code"], 409)
    return success_response(result)
