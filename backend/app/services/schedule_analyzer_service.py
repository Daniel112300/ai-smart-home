class ScheduleAnalyzerService:
    def __init__(self, repository, provider):
        self.repository = repository
        self.provider = provider

    def analyze(self):
        schedule = self.provider.today()
        self.repository.cache_schedule(schedule)
        return schedule
