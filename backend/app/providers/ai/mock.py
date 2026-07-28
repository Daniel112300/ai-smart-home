from uuid import uuid4

from app.providers.ai.base import BaseAiProvider


class MockAiProvider(BaseAiProvider):
    name = "mock"

    def generate_response(self, instructions, user_input, tools, context=None):
        return {
            "response_id": f"mock_{uuid4().hex}",
            "assistant_message": "目前使用 Mock AI Provider，已收到你的訊息。",
            "tool_calls": [],
            "usage": {},
            "model": "mock",
        }

    def continue_tool_response(self, response_id, tool_outputs, instructions, tools):
        return {
            "response_id": response_id,
            "assistant_message": "工具執行結果已處理。",
            "tool_calls": [],
            "usage": {},
            "model": "mock",
        }

    def health_check(self):
        return {"available": True, "provider": self.name}

    def analyze(self, context):
        return {
            "provider": self.name,
            "mode": "deterministic_rules",
            "summary": "使用專案既有 Decision Context 進行確定性分析。",
        }
