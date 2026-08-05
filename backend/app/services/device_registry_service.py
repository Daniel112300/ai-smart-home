class DeviceRegistryService:
    actuator_routes = {
        "air_conditioner": ("/ac/on", "/ac/off"),
        "living_room_light": ("/light/on", "/light/off"),
    }
    sensor_metrics = {
        "room_temperature": "temperature",
        "room_humidity": "humidity",
        "room_presence": "presence",
    }

    def __init__(self, repository):
        self.repository = repository

    def list_devices(self, filters=None, environment=None):
        return [
            self._public_device(device, environment)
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

    @classmethod
    def _public_device(cls, device, environment=None):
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
        public = {
            key: value for key, value in device.items()
            if key not in private_fields
        }
        gateway_status = ((environment or {}).get("gateway") or {}).get(
            "status", "unknown"
        )
        device_id = device["device_id"]
        expected_routes = cls.actuator_routes.get(device_id)
        mapped_actuator = bool(
            expected_routes
            and device.get("adapter_type") == "esp32_http"
            and device.get("control_path_on") == expected_routes[0]
            and device.get("control_path_off") == expected_routes[1]
        )
        metric = cls.sensor_metrics.get(device_id)
        mapped_sensor = bool(
            metric
            and device.get("adapter_type") == "esp32_sensor"
            and (environment or {}).get("source") == "ESP32 Sensor Data"
        )
        if mapped_actuator or mapped_sensor:
            connection_status = (
                "online" if gateway_status == "online" else
                "offline" if gateway_status == "offline" else "unknown"
            )
        elif device.get("adapter_type") == "mock":
            connection_status = "mock"
        else:
            connection_status = "not_configured"
        public["connection_status"] = connection_status
        public["controller_status"] = gateway_status if mapped_actuator else None
        public["controllable"] = mapped_actuator and bool(device.get("enabled"))
        public["read_only"] = mapped_sensor
        public["hardware_mapped"] = mapped_actuator or mapped_sensor
        if mapped_sensor:
            reading = (environment or {}).get(metric)
            public["sensor_reading"] = {
                "value": reading.get("value") if reading else None,
                "unit": reading.get("unit") if reading else None,
                "status": reading.get("status") if reading else "unknown",
                "measured_at": reading.get("measured_at") if reading else None,
            }
        else:
            public["sensor_reading"] = None
        return public
