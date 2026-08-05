from datetime import datetime, timezone


class DecisionEngineService:
    def __init__(self, repository, context_builder, ai_provider):
        self.repository = repository
        self.context_builder = context_builder
        self.ai_provider = ai_provider

    def get_context(self):
        return self.context_builder.build()

    def recommend(self):
        context = self.get_context()
        environment = context["environment"]
        presence = context["presence"]
        budget = context["budget"]
        devices = context["devices"]
        temperature = environment.get("indoor_temperature")
        recommendation = "維持目前狀態"
        confidence = 0.72
        explanation = "目前環境、舒適度與能源預算沒有需要立即調整的項目。"
        suggested_tool = None

        if (
            temperature is not None
            and temperature > 30
            and presence.get("presence") is True
            and budget.get("status") == "ok"
        ):
            recommendation = "開啟冷氣"
            confidence = 0.95
            explanation = (
                f"室內溫度 {temperature}°C、高於 30°C，偵測到有人且今日能源預算充足。"
            )
            suggested_tool = {
                "service": "DeviceControlService",
                "device_id": "air_conditioner",
                "action": "turn_on",
                "requires_confirmation": True,
            }
        elif presence.get("away"):
            active = [
                device_id for device_id, device in devices.items()
                if device["state"] == "on"
            ]
            if active:
                recommendation = "關閉無人空間中的運作設備"
                confidence = 0.9
                explanation = f"目前判定無人，仍有 {len(active)} 個 Device 開啟。"
                suggested_tool = {
                    "service": "DeviceControlService",
                    "device_ids": active,
                    "action": "turn_off",
                    "requires_confirmation": True,
                }
        elif budget.get("status") in {"warning", "exceeded"}:
            recommendation = "降低非必要能源使用"
            confidence = 0.88
            explanation = "今日能源使用已接近或超過 Budget。"

        decision = {
            "analysis": {
                "temperature": temperature,
                "presence": presence.get("presence"),
                "budget_status": budget.get("status"),
                "comfort_score": context["comfort"].get("comfort_score"),
                "provider": self.ai_provider.analyze(context),
            },
            "recommendation": recommendation,
            "confidence": confidence,
            "explanation": explanation,
            "suggested_tool": suggested_tool,
            "execution": {
                "status": "not_executed",
                "reason": "Decision Engine 僅提供推薦，不會自行控制 Device。",
            },
            "source": "mock_decision_engine",
            "created_at": datetime.now(timezone.utc),
        }
        return self.repository.save_decision_history(context, decision)

    def current_recommendation(self):
        return self.repository.get_latest_decision() or self.recommend()

    def budget(self):
        return self.context_builder.budget.current()

    def environment(self):
        weather = self.context_builder.weather.analyze()
        return self.context_builder.environment.analyze(weather)

    def weather(self):
        return self.context_builder.weather.analyze()

    def schedule(self):
        return self.context_builder.schedule.analyze()

    def history(self, limit=100):
        return self.repository.list_decision_history(limit)
