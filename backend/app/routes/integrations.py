from flask import Blueprint, current_app, request

from app.providers.calendar.google import CalendarProviderUnavailableError
from app.providers.weather.real import WeatherProviderUnavailableError
from app.services.calendar_service import CalendarConfigurationError
from app.utils.responses import error_response, success_response


integrations_blueprint = Blueprint("integrations", __name__)


def services():
    return current_app.extensions["services"]


@integrations_blueprint.get("/calendar/today")
def calendar_today():
    try:
        return success_response(services().calendar.today())
    except CalendarProviderUnavailableError as error:
        return error_response(str(error), "CALENDAR_DISCONNECTED", 503)


@integrations_blueprint.get("/calendar/upcoming")
def calendar_upcoming():
    try:
        limit = min(max(int(request.args.get("limit", 10)), 1), 50)
        return success_response(services().calendar.upcoming(limit))
    except CalendarProviderUnavailableError as error:
        return error_response(str(error), "CALENDAR_DISCONNECTED", 503)


@integrations_blueprint.get("/calendar/auth-url")
def calendar_auth_url():
    try:
        return success_response(services().calendar.authorization_url())
    except CalendarConfigurationError as error:
        return error_response(str(error), "CALENDAR_CONFIGURATION_ERROR", 409)


@integrations_blueprint.get("/calendar/oauth/callback")
def calendar_oauth_callback():
    try:
        return success_response(services().calendar.oauth_callback(
            request.url, request.args.get("state", "")
        ))
    except CalendarConfigurationError as error:
        return error_response(str(error), "CALENDAR_OAUTH_FAILED", 400)


@integrations_blueprint.get("/weather/current")
def weather_current():
    try:
        weather = services().weather_provider.current()
        services().repository.cache_weather(weather)
        return success_response(weather)
    except WeatherProviderUnavailableError as error:
        return error_response(str(error), "WEATHER_DISCONNECTED", 503)


@integrations_blueprint.get("/provider/status")
def provider_status():
    return success_response(services().provider_status.get())
