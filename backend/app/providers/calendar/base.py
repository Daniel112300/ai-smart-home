from abc import ABC, abstractmethod


class BaseCalendarProvider(ABC):
    name = "base"

    @abstractmethod
    def today(self):
        raise NotImplementedError

    @abstractmethod
    def upcoming(self, limit=10):
        raise NotImplementedError

    @abstractmethod
    def health_check(self):
        raise NotImplementedError
