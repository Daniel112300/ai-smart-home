class AIChatService:
    def __init__(self, device_service, sensor_service):
        self.device_service = device_service
        self.sensor_service = sensor_service

    def reply(self, message):
        normalized = message.strip()
        if "幾度" in normalized or "溫度" in normalized:
            reading = self.sensor_service.latest().get("temperature", {})
            return {"reply": f"目前室內溫度是 {reading.get('value', '未知')}°C。", "task": None}
        if "客廳燈" in normalized and "開" in normalized:
            device, error = self.device_service.execute_action(
                "living_room_light",
                "turn_on",
                "ai_chat",
            )
            return self._action_reply(device, error, "已透過 Device Module 開啟客廳燈。")
        if "冷氣" in normalized and "關" in normalized:
            device, error = self.device_service.execute_action(
                "air_conditioner",
                "turn_off",
                "ai_chat",
            )
            return self._action_reply(device, error, "已透過 Device Module 關閉冷氣。")
        if "排程" in normalized or "晚上十點" in normalized:
            return {
                "reply": "我已辨識為 Automation 建立需求；MVP 目前請至 Automation 頁面確認規則。",
                "task": {"type": "automation_draft", "status": "requires_confirmation"},
            }
        return {"reply": "這是 Mock AI 回覆。我可以查詢溫度、控制客廳燈或冷氣，以及協助辨識排程需求。", "task": None}

    def _action_reply(self, device, error, success_message):
        if error:
            return {"reply": error["message"], "task": {"status": "failed", "error": error}}
        return {
            "reply": success_message,
            "task": {"status": "succeeded", "device_id": device["device"]["device_id"]},
        }
