from datetime import datetime, timezone


class ContextBuilderService:
    def __init__(
        self,
        repository,
        budget,
        energy,
        environment,
        presence,
        comfort,
        schedule,
        weather,
        device_service,
        automation_service,
    ):
        self.repository = repository
        self.budget = budget
        self.energy = energy
        self.environment = environment
        self.presence = presence
        self.comfort = comfort
        self.schedule = schedule
        self.weather = weather
        self.devices = device_service
        self.automations = automation_service

    def build(self):
        weather = self.weather.analyze()
        environment = self.environment.analyze(weather)
        presence = self.presence.analyze()
        devices = self.devices.list_devices()
        latest_decision = self.repository.get_latest_decision()
        memory = None if not latest_decision else {
            "recommendation": latest_decision["recommendation"],
            "confidence": latest_decision["confidence"],
            "created_at": latest_decision["created_at"],
        }
        context = {
            "environment": environment,
            "weather": weather,
            "calendar": self.schedule.analyze(),
            "budget": self.budget.current(),
            "energy": self.energy.estimate(devices),
            "presence": presence,
            "comfort": self.comfort.analyze(environment, presence),
            "devices": {
                item["device_id"]: {
                    "name": item["name"],
                    "state": item["status"],
                    "enabled": item["enabled"],
                    "online": item.get("online"),
                }
                for item in devices
            },
            "automation": {
                "rules": self.automations.list_rules(),
                "active_count": len(self.automations.list_rules({"enabled": True})),
            },
            "memory": {
                "latest_decision": memory,
            },
            "current_recommendation": memory,
            "built_at": datetime.now(timezone.utc),
        }
        return self.repository.save_decision_context(context)
