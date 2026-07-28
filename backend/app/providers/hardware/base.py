from abc import ABC, abstractmethod


class HardwareProviderError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


class BaseHardwareProvider(ABC):
    name = "base"
    ALLOWED_PARAMETERS = {"temperature", "duration_minutes"}

    @classmethod
    def validate_parameters(cls, parameters):
        parameters = parameters or {}
        if not isinstance(parameters, dict):
            raise HardwareProviderError(
                "INVALID_PARAMETERS", "Device action parameters must be an object."
            )
        if set(parameters) - cls.ALLOWED_PARAMETERS:
            raise HardwareProviderError(
                "INVALID_PARAMETERS", "Device action contains unsupported parameters."
            )
        for key, value in parameters.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise HardwareProviderError(
                    "INVALID_PARAMETERS", f"{key} must be numeric."
                )
        if "temperature" in parameters and not 16 <= parameters["temperature"] <= 30:
            raise HardwareProviderError(
                "INVALID_PARAMETERS", "temperature must be between 16 and 30."
            )
        if "duration_minutes" in parameters and not 1 <= parameters["duration_minutes"] <= 1440:
            raise HardwareProviderError(
                "INVALID_PARAMETERS", "duration_minutes must be between 1 and 1440."
            )
        return parameters

    @abstractmethod
    def health_check(self):
        raise NotImplementedError

    @abstractmethod
    def get_status(self):
        raise NotImplementedError

    @abstractmethod
    def get_sensors(self):
        raise NotImplementedError

    @abstractmethod
    def execute_device_action(self, device_key, action, parameters=None):
        raise NotImplementedError
