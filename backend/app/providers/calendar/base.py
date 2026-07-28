from abc import ABC, abstractmethod


class BaseCalendarProvider(ABC):
    @abstractmethod
    def today(self):
        raise NotImplementedError
