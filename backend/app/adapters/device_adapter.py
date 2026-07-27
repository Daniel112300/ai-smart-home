from abc import ABC, abstractmethod


class DeviceAdapter(ABC):
    adapter_type = "unknown"

    @abstractmethod
    def health_check(self, device, force=False):
        raise NotImplementedError

    @abstractmethod
    def execute_action(self, device, action):
        raise NotImplementedError

    @abstractmethod
    def get_status(self, device):
        raise NotImplementedError
