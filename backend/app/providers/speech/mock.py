from app.providers.speech.base import BaseSpeechProvider


class MockSpeechProvider(BaseSpeechProvider):
    name = "mock"

    def transcribe_audio(self, audio, filename, content_type):
        return {"provider": self.name, "transcript": "請告訴我目前的家庭狀態"}

    def synthesize_speech(self, text):
        return {
            "provider": self.name, "text": text,
            "audio": None, "content_type": None,
        }

    def health_check(self):
        return {"provider": self.name, "status": "Mock", "available": True}
