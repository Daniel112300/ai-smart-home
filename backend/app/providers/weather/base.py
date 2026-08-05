from abc import ABC, abstractmethod


class BaseWeatherProvider(ABC):
    name = "base"

    @abstractmethod
    def current(self):
        raise NotImplementedError

    @abstractmethod
    def health_check(self):
        raise NotImplementedError
