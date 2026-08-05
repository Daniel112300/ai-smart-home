from uuid import uuid4

from app.providers.ai.base import BaseAiProvider


class MockAiProvider(BaseAiProvider):
    name = "mock"

    DEVICE_ALIASES = {
        "冷氣": "air_conditioner",
        "空調": "air_conditioner",
        "風扇": "fan",
        "客廳燈": "living_room_light",
        "臥室燈": "bedroom_light",
        "燈": "living_room_light",
    }

    def generate_response(self, instructions, user_input, tools, context=None):
        context = context or {}
        user_message = user_input.splitlines()[0]
        tool_call = self._control_intent(user_message)
        if tool_call:
            return {
                "response_id": f"mock_{uuid4().hex}",
                "assistant_message": "我可以替你執行這項設備操作，請先確認下方待執行 Action。",
                "tool_calls": [tool_call],
                "usage": {},
                "model": "mock-context-agent",
            }
        return {
            "response_id": f"mock_{uuid4().hex}",
            "assistant_message": self._context_answer(context),
            "tool_calls": [],
            "usage": {},
            "model": "mock-context-agent",
        }

    def continue_tool_response(self, response_id, tool_outputs, instructions, tools):
        output = (tool_outputs or [{}])[0].get("output", {})
        error = output.get("error") if isinstance(output, dict) else None
        message = (
            f"設備操作失敗：{error.get('message', '未知錯誤')}"
            if error
            else "設備操作已完成，Device 狀態與 History 已同步更新。"
        )
        return {
            "response_id": response_id,
            "assistant_message": message,
            "tool_calls": [],
            "usage": {},
            "model": "mock-context-agent",
        }

    def health_check(self):
        return {"available": True, "provider": self.name}

    def analyze(self, context):
        return {
            "provider": self.name,
            "mode": "deterministic_rules",
            "summary": self._context_answer(context),
        }

    def _control_intent(self, text):
        device_id = next(
            (device for alias, device in self.DEVICE_ALIASES.items() if alias in text),
            None,
        )
        if not device_id:
            return None
        if any(word in text for word in ("開", "啟動", "打開")):
            action = "turn_on"
        elif any(word in text for word in ("關", "停止", "關閉")):
            action = "turn_off"
        else:
            return None
        return {
            "call_id": f"mock_call_{uuid4().hex}",
            "name": "control_device",
            "arguments": {"device_id": device_id, "action": action},
        }

    @staticmethod
    def _context_answer(context):
        environment = context.get("environment") or {}
        presence = context.get("presence") or {}
        weather = context.get("weather") or {}
        budget = context.get("budget") or {}
        calendar = context.get("calendar") or {}
        comfort = context.get("comfort") or {}
        recommendation = context.get("current_recommendation") or {}
        temperature = environment.get("indoor_temperature")
        humidity = environment.get("indoor_humidity")
        condition = weather.get("condition") or weather.get("weather") or "天氣資料正常"
        warning = "，室外有高溫警示" if weather.get("heat_warning") else ""
        remaining = budget.get("today_remaining")
        next_event = calendar.get("next_event")
        if isinstance(next_event, dict):
            next_event = next_event.get("title") or next_event.get("summary")
        suggestion = (
            recommendation.get("recommendation")
            if isinstance(recommendation, dict)
            else recommendation
        )
        if not suggestion:
            preferred = comfort.get("preferred_temperature", 26)
            suggestion = (
                "若溫度持續升高，我建議開啟冷氣"
                if temperature is not None and temperature >= preferred
                else "目前建議維持現況"
            )
        parts = [
            f"目前室內溫度 {temperature:.1f}°C" if temperature is not None else "室內溫度尚無資料",
            f"濕度 {humidity:.0f}%" if humidity is not None else "濕度尚無資料",
            "家中有人" if presence.get("presence") else "目前無人在家",
            f"目前天氣為 {condition}{warning}",
            f"今日剩餘預算約 {remaining:.2f} 元" if remaining is not None else "今日預算尚無資料",
            f"下一個行程：{next_event}" if next_event else "今日暫無下一個行程",
        ]
        return "、".join(parts) + f"。AI 建議：{suggestion}。"
