from app.hardware_ports import (
    RESERVED_GPIO_NUMBERS,
    SUPPORTED_CAPABILITIES,
    SUPPORTED_DEVICE_TYPES,
)


class PortValidationService:
    def __init__(self, repository):
        self.repository = repository

    def validate_device_definition(self, device_type, capabilities):
        if device_type not in SUPPORTED_DEVICE_TYPES:
            return self._error("INVALID_DEVICE_TYPE", "不支援此 Device Type。")
        invalid = set(capabilities) - SUPPORTED_CAPABILITIES
        if not capabilities or invalid:
            return self._error("INVALID_CAPABILITY", "包含不支援的 Capability。")
        return None

    def validate_port_assignment(self, port_key, device_type, capabilities, device_id=None):
        port = self.repository.get_port(port_key)
        if not port:
            return self._error("PORT_NOT_FOUND", "找不到指定 Port。")
        if port["status"] in {"error", "disabled"}:
            return self._error("PORT_NOT_AVAILABLE", "Port 無法配置。")
        if port["status"] != "available" and port.get("assigned_device_id") != device_id:
            return self._error("PORT_NOT_AVAILABLE", "Port 已被保留或配置。")
        if port.get("assigned_device_id") not in {None, device_id}:
            return self._error("PORT_NOT_AVAILABLE", "Port 已被其他 Device 使用。")
        if device_type not in port["supported_device_types"]:
            return self._error("PORT_NOT_COMPATIBLE", "Port 不支援此 Device Type。")
        if not set(capabilities).issubset(set(port["supported_capabilities"])):
            return self._error("PORT_NOT_COMPATIBLE", "Port 不支援要求的 Capability。")
        gpio_numbers = {
            number for number in (
                port.get("gpio_number"),
                port.get("secondary_gpio_number"),
            )
            if number is not None
        }
        if gpio_numbers.intersection(RESERVED_GPIO_NUMBERS):
            return self._error("RESERVED_GPIO", "Port 使用開發保留 GPIO，無法配置。")
        conflict = self.repository.find_gpio_conflict(port, device_id)
        if conflict:
            return self._error("GPIO_CONFLICT", "Port 的 GPIO 已被其他 Device 使用。")
        assigned_ports = self.repository.list_device_ports(device_id) if device_id else []
        if any(item["port_key"] != port_key for item in assigned_ports):
            return self._error("PROVISIONING_CONFLICT", "Device 已配置其他不相容 Port。")
        return None

    @staticmethod
    def _error(code, message):
        return {"code": code, "message": message}
