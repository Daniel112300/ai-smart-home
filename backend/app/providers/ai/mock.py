from app.providers.ai.base import BaseAiProvider


class MockAiProvider(BaseAiProvider):
    name = "mock"

    def analyze(self, context):
        return {
            "provider": self.name,
            "mode": "deterministic_rules",
            "summary": "使用本機規則分析 Decision Context，未呼叫外部 AI。",
        }
