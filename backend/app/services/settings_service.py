class SettingsValidationError(Exception):
    pass


class SettingsService:
    ENERGY_FIELDS = {
        "monthly_budget", "electricity_price_per_kwh",
        "air_conditioner_power_w", "fan_power_w", "light_power_w",
        "billing_start_day",
    }
    COMFORT_FIELDS = {
        "preferred_temperature", "preferred_humidity", "sleep_temperature",
        "away_temperature", "auto_control", "auto_suggest",
    }

    def __init__(self, repository):
        self.repository = repository

    def energy(self):
        return self.repository.get_energy_settings()

    def update_energy(self, payload):
        self._only(payload, self.ENERGY_FIELDS)
        numeric_positive = self.ENERGY_FIELDS - {"billing_start_day"}
        if any(float(payload[key]) < 0 for key in numeric_positive if key in payload):
            raise SettingsValidationError("Energy Settings 不可為負數。")
        if "billing_start_day" in payload and not 1 <= int(payload["billing_start_day"]) <= 28:
            raise SettingsValidationError("Billing Start Day 必須介於 1 到 28。")
        return self.repository.update_energy_settings(payload)

    def comfort(self):
        return self.repository.get_comfort_preferences()

    def update_comfort(self, payload):
        self._only(payload, self.COMFORT_FIELDS)
        for key in (
            "preferred_temperature", "sleep_temperature", "away_temperature"
        ):
            if key in payload and not 16 <= float(payload[key]) <= 35:
                raise SettingsValidationError("溫度必須介於 16 到 35°C。")
        if "preferred_humidity" in payload and not 0 <= float(payload["preferred_humidity"]) <= 100:
            raise SettingsValidationError("濕度必須介於 0 到 100%。")
        return self.repository.update_comfort_preferences(payload)

    @staticmethod
    def _only(payload, allowed):
        if not payload or not payload.keys() <= allowed:
            raise SettingsValidationError("Settings 欄位不正確。")
