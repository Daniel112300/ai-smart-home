class ComfortAnalyzerService:
    def __init__(self, repository):
        self.repository = repository

    def analyze(self, environment, presence):
        preferences = self.repository.get_comfort_preferences() or {
            "preferred_temperature": 26.0,
            "preferred_humidity": 60.0,
            "sleep_temperature": 27.0,
            "away_temperature": 29.0,
            "source": "mock",
        }
        for field in (
            "preferred_temperature", "preferred_humidity",
            "sleep_temperature", "away_temperature",
        ):
            preferences[field] = float(preferences[field])
        temperature = environment.get("indoor_temperature")
        humidity = environment.get("indoor_humidity")
        if temperature is None or humidity is None:
            score = None
            status = "unknown"
        else:
            target = (
                preferences["away_temperature"]
                if presence["away"]
                else preferences["preferred_temperature"]
            )
            penalty = abs(temperature - target) * 8 + abs(humidity - preferences["preferred_humidity"]) * 0.6
            score = max(0, min(100, round(100 - penalty)))
            status = "comfortable" if score >= 80 else "attention" if score >= 60 else "uncomfortable"
        return {**preferences, "comfort_score": score, "status": status}
