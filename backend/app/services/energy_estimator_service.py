class EnergyEstimatorService:
    POWER_KW = {
        "ir_device": 1.1,
        "fan": 0.06,
        "light": 0.012,
        "relay": 0.08,
    }

    def __init__(self, repository):
        self.repository = repository

    def estimate(self, devices):
        active = [
            item for item in devices
            if item.get("status") == "on" and item.get("enabled")
        ]
        current_kw = round(sum(
            self.POWER_KW.get(item.get("device_type"), 0.02)
            for item in active
        ), 3)
        today_kwh = round(current_kw * 3.5, 3)
        return {
            "active_device_count": len(active),
            "current_power_kw": current_kw,
            "today_estimated_kwh": today_kwh,
            "predicted_daily_kwh": round(today_kwh + current_kw * 4, 3),
            "source": "mock_estimator",
        }
