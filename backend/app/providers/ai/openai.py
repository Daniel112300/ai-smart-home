from app.providers.ai.base import BaseAiProvider


class OpenAiProvider(BaseAiProvider):
    def analyze(self, context):
        raise NotImplementedError("OpenAI Provider 尚未啟用。")
