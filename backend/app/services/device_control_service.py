class DeviceControlService:
    private_configuration_fields = {
        "controller_host",
        "controller_port",
        "control_path_on",
        "control_path_off",
        "status_path",
        "controller_http_method",
        "timeout_seconds",
        "allow_simulation_when_offline",
    }

    def __init__(
        self, repository, adapter_resolver, device_registry=None,
        hardware_provider=None,
    ):
        self.repository = repository
        self.adapter_resolver = adapter_resolver
        self.device_registry = device_registry
        self.hardware_provider = hardware_provider

    def list_devices(self):
        return [
            self._public_device(device)
            for device in self.repository.list_devices()
        ]

    def get_device(self, device_id):
        device = self.repository.get_device(device_id)
        return self._public_device(device) if device else None

    def execute_action(self, device_id, action, source, parameters=None):
        device = self.repository.get_device(device_id)
        if not device:
            return None, {"code": "DEVICE_NOT_FOUND", "message": "找不到指定 Device。"}
        if device.get("adapter_type") == "unconfigured":
            self._record_failure(
                device, action, source, "DEVICE_NOT_CONFIGURED",
                "此設備尚未設定實體硬體，無法控制。",
                adapter_type="unconfigured", controller_status="not_configured",
            )
            return None, {
                "code": "DEVICE_NOT_CONFIGURED",
                "message": "此設備尚未設定實體硬體，無法控制。",
            }
        if device.get("adapter_type") == "esp32_sensor":
            self._record_failure(
                device, action, source, "DEVICE_READ_ONLY",
                "感測器為唯讀設備，無法執行開啟或關閉。",
                adapter_type="esp32_sensor", controller_status="online",
            )
            return None, {
                "code": "DEVICE_READ_ONLY",
                "message": "感測器為唯讀設備，無法執行開啟或關閉。",
            }
        if device.get("provisioning_status", "active") != "active":
            self._record_failure(
                device,
                action,
                source,
                "DEVICE_NOT_ACTIVE",
                "Device 尚未完成註冊，無法進入固定控制通道。",
            )
            return None, {
                "code": "DEVICE_NOT_ACTIVE",
                "message": "Device 尚未完成註冊，無法進入固定控制通道。",
            }
        if not device["enabled"]:
            self._record_failure(
                device,
                action,
                source,
                "DEVICE_DISABLED",
                "Device 已停用，無法控制。",
            )
            return None, {"code": "DEVICE_DISABLED", "message": "Device 已停用，無法控制。"}
        if action not in {"turn_on", "turn_off"} or action not in device["capabilities"]:
            self._record_failure(
                device,
                action,
                source,
                "ACTION_UNSUPPORTED",
                "Device 不支援此 Action。",
            )
            return None, {"code": "ACTION_UNSUPPORTED", "message": "Device 不支援此 Action。"}

        if (
            not (
                device_id in {"air_conditioner", "living_room_light"}
                and device.get("adapter_type") == "esp32_http"
                and self.adapter_resolver.esp32_adapter.defaults.get("host")
            )
            and self.hardware_provider
            and device_id in {
                "air_conditioner", "fan", "living_room_light", "bedroom_light",
            }
        ):
            return self._execute_hardware(device, action, source, parameters)

        adapter = self.adapter_resolver.resolve(device)
        adapter_result = adapter.execute_action(device, action)
        if not adapter_result["success"]:
            if self._can_simulate(device, adapter_result):
                return self._simulate_offline_control(
                    device,
                    action,
                    source,
                    adapter_result,
                )
            self._record_failure(
                device,
                action,
                source,
                adapter_result["code"],
                adapter_result["message"],
                adapter_type=adapter.adapter_type,
                controller_status=adapter_result.get("controller_status", "unknown"),
            )
            return None, adapter_result

        persisted = self.repository.persist_device_control(
            device_id=device_id,
            action=action,
            previous_state=device["status"],
            new_state=adapter_result["state"],
            source=source,
            result="success",
            message=adapter_result["message"],
            adapter_type=adapter.adapter_type,
            simulated=adapter_result["simulated"],
            controller_status=adapter_result["controller_status"],
        )
        return self._control_response(
            persisted["device"],
            adapter.adapter_type,
            adapter_result["simulated"],
            adapter_result["controller_status"],
        ), None

    def _execute_hardware(self, device, action, source, parameters):
        from app.providers.hardware.base import HardwareProviderError
        try:
            result = self.hardware_provider.execute_device_action(
                device["device_id"], action, parameters
            )
        except HardwareProviderError as error:
            self._record_failure(
                device, action, source, error.code, error.message,
                adapter_type=self.hardware_provider.name,
                controller_status="offline",
            )
            return None, {"code": error.code, "message": error.message}
        status = "mock" if self.hardware_provider.name == "mock" else "online"
        persisted = self.repository.persist_device_control(
            device_id=device["device_id"], action=action,
            previous_state=device["status"], new_state=result["state"],
            source=source, result="success",
            message="Hardware Provider 執行成功。",
            adapter_type=self.hardware_provider.name,
            simulated=bool(result.get("simulated", False)),
            controller_status=status,
        )
        return self._control_response(
            persisted["device"], self.hardware_provider.name,
            bool(result.get("simulated", False)), status,
        ), None

    def _simulate_offline_control(self, device, action, source, controller_result):
        mock_adapter = self.adapter_resolver.mock_adapter
        simulated_result = mock_adapter.execute_action(device, action)
        message = "ESP32 離線，已使用模擬控制。"
        persisted = self.repository.persist_device_control(
            device_id=device["device_id"],
            action=action,
            previous_state=device["status"],
            new_state=simulated_result["state"],
            source=source,
            result="success",
            message=message,
            adapter_type="esp32_http",
            simulated=True,
            controller_status=controller_result.get("controller_status", "offline"),
        )
        return self._control_response(
            persisted["device"],
            "esp32_http",
            True,
            controller_result.get("controller_status", "offline"),
        ), None

    def _can_simulate(self, device, adapter_result):
        return (
            device.get("adapter_type") == "esp32_http"
            and adapter_result["code"] in {
                "DEVICE_CONTROLLER_OFFLINE",
                "DEVICE_CONTROLLER_TIMEOUT",
            }
            and self.adapter_resolver.simulation_allowed(device)
        )

    def _control_response(self, device, adapter_type, simulated, controller_status):
        return {
            "device": self._public_device(
                device,
                controller_status_override=controller_status,
            ),
            "simulated": simulated,
            "adapter": adapter_type,
            "controller_status": controller_status,
        }

    def _record_failure(
        self,
        device,
        action,
        source,
        error_code,
        message,
        adapter_type=None,
        controller_status="unknown",
    ):
        adapter = self.adapter_resolver.resolve(device)
        self.repository.persist_device_control(
            device_id=device["device_id"],
            action=action,
            previous_state=device["status"],
            new_state=device["status"],
            source=source,
            result="failed",
            error_code=error_code,
            message=message,
            adapter_type=adapter_type or adapter.adapter_type,
            simulated=False,
            controller_status=controller_status,
        )

    def set_enabled(self, device_id, enabled, source):
        device = self.repository.get_device(device_id)
        if not device:
            return None, {"code": "DEVICE_NOT_FOUND", "message": "找不到指定 Device。"}
        if device.get("adapter_type") in {"unconfigured", "esp32_sensor"}:
            return None, {
                "code": "DEVICE_NOT_CONFIGURED"
                if device.get("adapter_type") == "unconfigured"
                else "DEVICE_READ_ONLY",
                "message": "此設備不支援啟用或停用操作。",
            }
        if device.get("provisioning_status", "active") != "active":
            return None, {
                "code": "DEVICE_NOT_ACTIVE",
                "message": "Device 尚未完成註冊，無法變更固定控制狀態。",
            }
        adapter = self.adapter_resolver.resolve(device)
        controller_status = self.adapter_resolver.status(device).get("status", "unknown")
        action = "enable" if enabled else "disable"
        persisted = self.repository.persist_device_control(
            device_id=device_id,
            action=action,
            previous_state="enabled" if device["enabled"] else "disabled",
            new_state="enabled" if enabled else "disabled",
            source=source,
            result="success",
            message=f"Device 已{'啟用' if enabled else '停用'}。",
            adapter_type=adapter.adapter_type,
            simulated=True,
            controller_status=controller_status,
        )
        return self._control_response(
            persisted["device"],
            adapter.adapter_type,
            True,
            controller_status,
        ), None

    def controller_status(self, device_id, force=True):
        device = self.repository.get_device(device_id)
        if not device:
            return None, {"code": "DEVICE_NOT_FOUND", "message": "找不到指定 Device。"}
        if device.get("adapter_type") in {"unconfigured", "esp32_sensor"}:
            configured = device.get("adapter_type") == "esp32_sensor"
            return {
                "device_id": device_id,
                "adapter": device.get("adapter_type"),
                "controller_status": "unknown" if configured else "not_configured",
                "online": False,
                "last_checked": None,
                "response_time_ms": None,
            }, None
        adapter = self.adapter_resolver.resolve(device)
        status = self.adapter_resolver.status(device, force=force)
        return {
            "device_id": device_id,
            "adapter": adapter.adapter_type,
            "controller_status": status["status"],
            "online": status["online"],
            "last_checked": status.get("last_checked"),
            "response_time_ms": status.get("response_time_ms"),
        }, None

    def first_esp32_controller_status(self):
        device = next(
            (
                item for item in self.repository.list_devices()
                if item.get("adapter_type") == "esp32_http"
            ),
            None,
        )
        if not device:
            return {
                "status": "unknown",
                "online": False,
                "last_checked": None,
                "response_time_ms": None,
            }
        return self.adapter_resolver.status(device, force=True)

    def _public_device(self, device, controller_status_override=None):
        if not device:
            return None
        if device.get("adapter_type") == "unconfigured":
            public = {
                key: value for key, value in device.items()
                if key not in self.private_configuration_fields
            }
            public.update({
                "adapter_type": "unconfigured",
                "controller_status": "not_configured",
                "connection_status": "not_configured",
                "online": False,
            })
            return public
        adapter = self.adapter_resolver.resolve(device)
        status = self.adapter_resolver.status(device)
        controller_status = controller_status_override or status["status"]
        public = {
            key: value
            for key, value in device.items()
            if key not in self.private_configuration_fields
        }
        public["adapter_type"] = adapter.adapter_type
        public["controller_status"] = controller_status
        public["online"] = (
            True
            if adapter.adapter_type == "mock"
            else controller_status == "online"
            if controller_status != "unknown"
            else None
        )
        return public
