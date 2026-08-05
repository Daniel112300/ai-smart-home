from abc import ABC, abstractmethod


class EspClawClient(ABC):
    @abstractmethod
    def create_skill(self, provisioning_request):
        raise NotImplementedError

    @abstractmethod
    def test_skill(self, skill_reference):
        raise NotImplementedError

    @abstractmethod
    def remove_skill(self, skill_reference):
        raise NotImplementedError

    @abstractmethod
    def get_status(self):
        raise NotImplementedError
