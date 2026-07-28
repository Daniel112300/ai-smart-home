class WeatherAnalyzerService:
    def __init__(self, repository, provider):
        self.repository = repository
        self.provider = provider

    def analyze(self):
        weather = self.provider.current()
        self.repository.cache_weather(weather)
        return weather
