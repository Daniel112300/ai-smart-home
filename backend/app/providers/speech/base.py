from abc import ABC, abstractmethod


class BaseSpeechProvider(ABC):
    @abstractmethod
    def synthesize(self, text):
        raise NotImplementedError
