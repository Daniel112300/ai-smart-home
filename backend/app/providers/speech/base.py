from abc import ABC, abstractmethod


class SpeechProviderError(Exception):
    pass


class BaseSpeechProvider(ABC):
    name = "base"

    @abstractmethod
    def transcribe_audio(self, audio, filename, content_type):
        raise NotImplementedError

    @abstractmethod
    def synthesize_speech(self, text):
        raise NotImplementedError

    @abstractmethod
    def health_check(self):
        raise NotImplementedError

    def synthesize(self, text):
        return self.synthesize_speech(text)
