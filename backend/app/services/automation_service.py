class AutomationService:
    def __init__(self, repository):
        self.repository = repository

    def list_rules(self):
        return self.repository.list_automations()

    def set_enabled(self, automation_id, enabled):
        return self.repository.update_automation(automation_id, enabled)
