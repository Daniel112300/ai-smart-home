from abc import ABC, abstractmethod


class BaseRepository(ABC):
    @abstractmethod
    def list_devices(self):
        raise NotImplementedError

    @abstractmethod
    def get_device(self, device_id):
        raise NotImplementedError

    @abstractmethod
    def update_device(self, device_id, updates):
        raise NotImplementedError

    @abstractmethod
    def add_history(self, entry):
        raise NotImplementedError
