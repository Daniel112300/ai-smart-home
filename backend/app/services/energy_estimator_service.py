class EnergyEstimatorService:
    def __init__(self, repository):
        self.repository = repository

    def estimate(self, devices):
        settings = self.repository.get_energy_settings()
        power_watts = {
            "ir_device": float(settings["air_conditioner_power_w"]),
            "fan": float(settings["fan_power_w"]),
            "light": float(settings["light_power_w"]),
        }
        active = [
            item for item in devices
            if item.get("status") == "on" and item.get("enabled")
        ]
        current_watts = sum(
            power_watts.get(item.get("device_type"), 0) for item in active
        )
        current_kw = round(current_watts / 1000, 3)
        predicted_daily_kwh = round(current_kw * 24, 3)
        return {
            "active_device_count": len(active),
            "current_power_w": round(current_watts),
            "current_power_kw": current_kw,
            "today_estimated_kwh": predicted_daily_kwh,
            "predicted_daily_kwh": predicted_daily_kwh,
            "predicted_daily_cost": round(
                predicted_daily_kwh * float(settings["electricity_price_per_kwh"]), 2
            ),
            "power_settings": {
                key: settings[key] for key in (
                    "air_conditioner_power_w", "fan_power_w", "light_power_w"
                )
            },
            "source": settings.get("source", "repository_calculator"),
        }
