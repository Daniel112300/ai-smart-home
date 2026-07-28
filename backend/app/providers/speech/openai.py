from app.providers.speech.base import BaseSpeechProvider


class OpenAiSpeechProvider(BaseSpeechProvider):
    def synthesize(self, text):
        raise NotImplementedError("OpenAI Speech Provider 尚未啟用。")
