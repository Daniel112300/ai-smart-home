class BudgetService:
    def __init__(self, repository):
        self.repository = repository

    def current(self):
        budget = self.repository.get_current_energy_budget()
        if budget:
            for field in (
                "budget_kwh", "used_kwh", "remaining_kwh", "usage_ratio",
            ):
                budget[field] = float(budget[field])
            return budget
        return {
            "period": "daily",
            "budget_kwh": 12.0,
            "used_kwh": 4.2,
            "remaining_kwh": 7.8,
            "usage_ratio": 0.35,
            "status": "ok",
            "source": "mock",
        }
