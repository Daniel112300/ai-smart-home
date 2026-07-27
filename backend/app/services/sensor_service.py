class SensorService:
    def __init__(self, repository):
        self.repository = repository

    def readings(self):
        return self.repository.list_sensor_readings()

    def latest(self):
        return {
            item["metric"]: item
            for item in self.repository.list_sensor_readings()
        }
