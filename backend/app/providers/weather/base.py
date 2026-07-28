from abc import ABC, abstractmethod


class BaseWeatherProvider(ABC):
    @abstractmethod
    def current(self):
        raise NotImplementedError
