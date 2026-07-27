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

    @abstractmethod
    def persist_device_control(
        self,
        device_id,
        action,
        previous_state,
        new_state,
        source,
        result,
        error_code=None,
        message=None,
        adapter_type="mock",
        simulated=True,
        controller_status="unknown",
    ):
        raise NotImplementedError

    @abstractmethod
    def list_control_history(self, limit=100):
        raise NotImplementedError
