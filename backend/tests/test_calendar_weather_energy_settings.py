import json
import unittest
from datetime import datetime, timezone

from app import create_app
from app.providers.calendar.google import GoogleCalendarProvider
from app.providers.weather.real import RealWeatherProvider
from app.repositories.mock_repository import MockRepository
from app.services.budget_service import BudgetService


class FakeCalendarRequest:
    def __init__(self, payload):
        self.payload = payload

    def execute(self):
        return self.payload


class FakeCalendarEvents:
    def __init__(self, payload):
        self.payload = payload
        self.arguments = None

    def list(self, **arguments):
        self.arguments = arguments
        return FakeCalendarRequest(self.payload)


class FakeCalendarApi:
    def __init__(self, payload):
        self.resource = FakeCalendarEvents(payload)

    def events(self):
        return self.resource


class FakeWeatherResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


class CalendarWeatherEnergySettingsTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "USE_MOCK_REPOSITORY": True,
            "CALENDAR_PROVIDER": "mock",
            "WEATHER_PROVIDER": "mock",
        })
        self.client = self.app.test_client()

    def test_google_calendar_reads_only_primary_events(self):
        repository = MockRepository()
        repository.save_calendar_token({
            "provider": "google", "refresh_token": "refresh",
        })
        api = FakeCalendarApi({"items": [{
            "id": "event_1", "summary": "Project Review",
            "start": {"dateTime": "2030-01-01T10:00:00+08:00"},
            "end": {"dateTime": "2030-01-01T11:00:00+08:00"},
        }]})
        provider = GoogleCalendarProvider(
            repository,
            {"GOOGLE_CALENDAR_CLIENT_ID": "id", "GOOGLE_CALENDAR_CLIENT_SECRET": "secret"},
            service_builder=lambda _token: api,
        )
        events = provider.upcoming()
        self.assertEqual(events[0]["title"], "Project Review")
        self.assertEqual(api.resource.arguments["calendarId"], "primary")
        self.assertTrue(api.resource.arguments["singleEvents"])

    def test_real_weather_maps_open_meteo_response(self):
        payload = {
            "current": {
                "time": "2030-01-01T12:00",
                "temperature_2m": 35.2,
                "relative_humidity_2m": 70,
                "apparent_temperature": 38.1,
                "weather_code": 61,
            },
            "hourly": {
                "time": ["2030-01-01T12:00"],
                "precipitation_probability": [80],
            },
        }
        provider = RealWeatherProvider({
            "WEATHER_API_URL": "https://weather.test",
            "WEATHER_LATITUDE": "25.0",
            "WEATHER_LONGITUDE": "121.5",
            "WEATHER_TIMEOUT_SECONDS": 1,
            "WEATHER_HEAT_WARNING_CELSIUS": 36,
        }, opener=lambda *_args, **_kwargs: FakeWeatherResponse(payload))
        weather = provider.current()
        self.assertEqual(weather["weather"], "rain")
        self.assertEqual(weather["rain_probability"], 80)
        self.assertTrue(weather["heat_warning"])
        self.assertEqual(weather["mode"], "real")

    def test_energy_settings_crud_and_validation(self):
        result = self.client.put("/api/v1/settings/energy", json={
            "monthly_budget": 3000,
            "electricity_price_per_kwh": 4,
            "air_conditioner_power_w": 1200,
            "fan_power_w": 70,
            "light_power_w": 15,
            "billing_start_day": 5,
        })
        self.assertEqual(result.status_code, 200)
        self.assertEqual(
            self.client.get("/api/v1/settings/energy").get_json()["data"][
                "monthly_budget"
            ],
            3000,
        )
        invalid = self.client.put(
            "/api/v1/settings/energy", json={"billing_start_day": 29}
        )
        self.assertEqual(invalid.status_code, 422)

    def test_comfort_settings_crud_and_validation(self):
        result = self.client.put("/api/v1/settings/comfort", json={
            "preferred_temperature": 25,
            "preferred_humidity": 55,
            "sleep_temperature": 26,
            "away_temperature": 29,
            "auto_control": False,
            "auto_suggest": True,
        })
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.get_json()["data"]["preferred_temperature"], 25)
        invalid = self.client.put(
            "/api/v1/settings/comfort",
            json={"preferred_temperature": 50},
        )
        self.assertEqual(invalid.status_code, 422)

    def test_budget_calculation_uses_settings_not_openai(self):
        repository = MockRepository()
        repository.update_energy_settings({
            "monthly_budget": 1000,
            "electricity_price_per_kwh": 5,
            "billing_start_day": 1,
        })
        repository.get_energy_usage_for_period = lambda *_args: {
            "usage_kwh": 100, "source": "meter"
        }
        budget = BudgetService(repository).current()
        self.assertEqual(budget["current_cost"], 500)
        self.assertEqual(budget["remaining_budget"], 500)
        self.assertEqual(budget["remaining_kwh"], 100)
        self.assertEqual(budget["source"], "meter")

    def test_energy_estimator_uses_configured_device_power(self):
        services = self.app.extensions["services"]
        services.repository.update_energy_settings({
            "air_conditioner_power_w": 1500,
            "fan_power_w": 100,
            "light_power_w": 20,
        })
        devices = services.devices.list_devices()
        for device in devices:
            if device["device_id"] == "air_conditioner":
                device["status"] = "on"
        estimate = services.energy_estimator.estimate(devices)
        self.assertGreaterEqual(estimate["current_power_w"], 1500)
        self.assertEqual(estimate["power_settings"]["fan_power_w"], 100)

    def test_context_contains_real_sections_and_mock_labels(self):
        context = self.app.extensions["services"].context_builder.build()
        for key in (
            "environment", "weather", "calendar", "budget", "comfort",
            "presence", "devices", "automation", "memory",
            "current_recommendation",
        ):
            self.assertIn(key, context)
        self.assertEqual(context["weather"]["provider"], "mock")
        self.assertEqual(context["calendar"]["provider"], "mock")

    def test_provider_status_and_dashboard_fields(self):
        status = self.client.get("/api/v1/provider/status").get_json()["data"]
        self.assertEqual(status["ai"]["status"], "Mock")
        self.assertEqual(status["calendar"]["status"], "Mock")
        self.assertEqual(status["weather"]["status"], "Mock")
        dashboard = self.client.get("/api/v1/dashboard").get_json()["data"]
        self.assertIn("today_budget", dashboard["energy"])
        self.assertIn("next_event", dashboard["calendar"])
        self.assertIn("heat_warning", dashboard["weather"])

    def test_disconnected_real_providers_do_not_break_context(self):
        app = create_app({
            "TESTING": True, "USE_MOCK_REPOSITORY": True,
            "CALENDAR_PROVIDER": "google", "WEATHER_PROVIDER": "real",
            "GOOGLE_CALENDAR_CLIENT_ID": "", "GOOGLE_CALENDAR_CLIENT_SECRET": "",
            "WEATHER_LATITUDE": "", "WEATHER_LONGITUDE": "",
        })
        context = app.extensions["services"].context_builder.build()
        self.assertTrue(context["calendar"]["stale"])
        self.assertTrue(context["weather"]["stale"])
        status = app.test_client().get("/api/v1/provider/status").get_json()["data"]
        self.assertEqual(status["calendar"]["status"], "Disconnected")
        self.assertEqual(status["weather"]["status"], "Disconnected")

    def test_calendar_and_weather_mock_apis(self):
        self.assertEqual(self.client.get("/api/v1/calendar/today").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/weather/current").status_code, 200)

    def test_migration_and_mysql_contract(self):
        from pathlib import Path
        from app.repositories.mysql_repository import MySqlRepository
        migration = (
            Path(__file__).parents[1] / "migrations" /
            "012_calendar_weather_settings.sql"
        ).read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE IF NOT EXISTS user_preferences", migration)
        self.assertIn("CREATE TABLE IF NOT EXISTS energy_settings", migration)
        self.assertIn("CREATE TABLE IF NOT EXISTS calendar_tokens", migration)
        for method in (
            "get_energy_settings", "update_energy_settings",
            "get_energy_usage_for_period", "get_calendar_token",
            "save_calendar_token", "update_comfort_preferences",
        ):
            self.assertTrue(callable(getattr(MySqlRepository, method)))


if __name__ == "__main__":
    unittest.main()
