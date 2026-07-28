from app.providers.speech.base import BaseSpeechProvider


class MockSpeechProvider(BaseSpeechProvider):
    name = "mock"

    def synthesize(self, text):
        return {"provider": self.name, "text": text, "audio": None}
