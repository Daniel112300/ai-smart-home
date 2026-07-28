class DeviceRegistryService:
    def __init__(self, repository):
        self.repository = repository

    def list_devices(self, filters=None):
        return [
            self._public_device(device)
            for device in self.repository.list_registry_devices(filters or {})
        ]

    def find_device_by_name(self, name):
        normalized = name.strip().lower()
        return next(
            (
                device for device in self.repository.list_registry_devices({})
                if device["name"].strip().lower() == normalized
            ),
            None,
        )

    def find_devices_by_capability(self, capability):
        return self.repository.list_registry_devices({"capability": capability})

    def get_controllable_devices(self):
        return [
            device for device in self.repository.list_registry_devices({})
            if device["provisioning_status"] == "active"
            and device["enabled"]
            and any(item in device["capabilities"] for item in ("switch", "infrared_ac"))
        ]

    def get_sensor_devices(self):
        sensor_capabilities = {
            "temperature_sensor",
            "humidity_sensor",
            "presence_sensor",
        }
        return [
            device for device in self.repository.list_registry_devices({})
            if device["provisioning_status"] == "active"
            and sensor_capabilities.intersection(device["capabilities"])
        ]

    def resolve_device_reference(self, reference):
        normalized = reference.strip().lower()
        return next(
            (
                device for device in self.repository.list_registry_devices({})
                if normalized in {
                    device["device_key"].lower(),
                    device["name"].strip().lower(),
                }
            ),
            None,
        )

    @staticmethod
    def _public_device(device):
        private_fields = {
            "controller_host",
            "controller_port",
            "control_path_on",
            "control_path_off",
            "status_path",
            "controller_http_method",
            "timeout_seconds",
            "allow_simulation_when_offline",
            "skill_reference",
        }
        return {
            key: value for key, value in device.items()
            if key not in private_fields
        }
