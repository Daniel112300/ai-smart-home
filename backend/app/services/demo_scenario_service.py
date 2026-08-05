class DemoScenarioService:
    SCENARIOS = {
        "normal", "high_temperature", "high_humidity", "presence",
        "away", "energy_saving", "budget_risk", "weather_heat_warning",
    }

    def __init__(self, enabled, hardware, sensor_sync):
        self.enabled = enabled
        self.hardware = hardware
        self.sensor_sync = sensor_sync
        self.current = "normal"

    def list(self):
        return {"enabled": self.enabled, "current": self.current,
                "scenarios": sorted(self.SCENARIOS)}

    def activate(self, scenario):
        if not self.enabled:
            return None, {"code": "DEMO_MODE_DISABLED", "message": "Demo Mode 未啟用。"}
        if scenario not in self.SCENARIOS:
            return None, {"code": "DEMO_SCENARIO_NOT_FOUND", "message": "Demo Scenario 不存在。"}
        mapping = {
            "presence": "normal", "energy_saving": "away",
            "budget_risk": "normal", "weather_heat_warning": "high_temperature",
        }
        self.hardware.scenario = mapping.get(scenario, scenario)
        self.current = scenario
        result, error = self.sensor_sync.sync()
        return {"scenario": scenario, "sensor_sync": result}, error
