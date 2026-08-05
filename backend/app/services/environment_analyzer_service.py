class EnvironmentAnalyzerService:
    def __init__(self, sensor_service):
        self.sensors = sensor_service

    def analyze(self, weather):
        indoor = self.sensors.get_latest_environment_state()
        temperature = (
            indoor["temperature"]["value"] if indoor.get("temperature") else None
        )
        humidity = indoor["humidity"]["value"] if indoor.get("humidity") else None
        temperature = float(temperature) if temperature is not None else None
        humidity = float(humidity) if humidity is not None else None
        heat_index = None
        if temperature is not None and humidity is not None:
            heat_index = round(temperature + max(humidity - 50, 0) * 0.03, 1)
        return {
            "indoor_temperature": temperature,
            "indoor_humidity": humidity,
            "outdoor_temperature": weather["temperature"],
            "outdoor_humidity": weather["humidity"],
            "weather": weather["weather"],
            "heat_index": heat_index,
            "sensor_status": indoor["environment_status"],
            "source": indoor["source"],
            "measured_at": indoor["last_updated"],
        }
