import calendar
from datetime import datetime, timedelta, timezone


class BudgetService:
    def __init__(self, repository):
        self.repository = repository

    def current(self):
        settings = self.repository.get_energy_settings()
        now = datetime.now(timezone.utc)
        start, end = self._billing_period(now, int(settings["billing_start_day"]))
        usage = self.repository.get_energy_usage_for_period(start, end)
        used_kwh = float(usage["usage_kwh"])
        price = float(settings["electricity_price_per_kwh"])
        monthly_budget = float(settings["monthly_budget"])
        current_cost = round(used_kwh * price, 2)
        remaining = round(max(monthly_budget - current_cost, 0), 2)
        elapsed_days = max((now - start).days + 1, 1)
        period_days = max((end - start).days, 1)
        daily_average_cost = current_cost / elapsed_days
        estimated_month_end = round(daily_average_cost * period_days, 2)
        daily_budget = round(monthly_budget / period_days, 2)
        today_cost = round(daily_average_cost, 2)
        return {
            "period": "monthly",
            "billing_start_at": start,
            "billing_end_at": end,
            "monthly_budget": monthly_budget,
            "electricity_price_per_kwh": price,
            "current_usage_kwh": used_kwh,
            "budget_kwh": round(monthly_budget / price, 3) if price else 0,
            "used_kwh": used_kwh,
            "remaining_kwh": round(remaining / price, 3) if price else 0,
            "current_cost": current_cost,
            "remaining_budget": remaining,
            "daily_budget": daily_budget,
            "today_budget": daily_budget,
            "today_estimated_cost": today_cost,
            "today_remaining": round(max(daily_budget - today_cost, 0), 2),
            "estimated_month_end": estimated_month_end,
            "over_budget_risk": estimated_month_end > monthly_budget,
            "status": "over_budget_risk" if estimated_month_end > monthly_budget else "ok",
            "usage_ratio": round(current_cost / monthly_budget, 4)
            if monthly_budget else 1.0,
            "source": usage.get("source", "repository"),
        }

    @staticmethod
    def _billing_period(now, start_day):
        start_day = min(max(start_day, 1), 28)
        if now.day >= start_day:
            start = now.replace(day=start_day, hour=0, minute=0, second=0, microsecond=0)
        else:
            previous = now.replace(day=1) - timedelta(days=1)
            start = previous.replace(
                day=min(start_day, calendar.monthrange(previous.year, previous.month)[1]),
                hour=0, minute=0, second=0, microsecond=0,
            )
        next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        end = next_month.replace(day=start_day)
        return start, end
