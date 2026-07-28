from flask import Blueprint, current_app, request

from app.utils.responses import success_response


decision_blueprint = Blueprint("decision", __name__)


def engine():
    return current_app.extensions["services"].decision_engine


@decision_blueprint.get("/decision/context")
def decision_context():
    return success_response(engine().get_context())


@decision_blueprint.get("/decision/recommendation")
def decision_recommendation():
    return success_response(engine().recommend())


@decision_blueprint.get("/decision/budget")
def decision_budget():
    return success_response(engine().budget())


@decision_blueprint.get("/decision/environment")
def decision_environment():
    return success_response(engine().environment())


@decision_blueprint.get("/decision/weather")
def decision_weather():
    return success_response(engine().weather())


@decision_blueprint.get("/decision/schedule")
def decision_schedule():
    return success_response(engine().schedule())


@decision_blueprint.get("/decision/history")
def decision_history():
    limit = min(max(int(request.args.get("limit", 100)), 1), 500)
    return success_response(engine().history(limit))
