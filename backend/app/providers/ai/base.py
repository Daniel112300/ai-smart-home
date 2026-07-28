from abc import ABC, abstractmethod


class BaseAiProvider(ABC):
    @abstractmethod
    def analyze(self, context):
        raise NotImplementedError
