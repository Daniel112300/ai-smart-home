class MockDeviceAdapter:
    def execute(self, device, action, parameters):
        if action not in device["capabilities"]:
            return {"success": False, "code": "ACTION_UNSUPPORTED", "message": "Device 不支援此 Action。"}
        return {
            "success": True,
            "status": "on" if action == "turn_on" else "off",
            "simulated": True,
        }


class DeviceControlService:
    def __init__(self, repository, adapter=None):
        self.repository = repository
        self.adapter = adapter or MockDeviceAdapter()

    def list_devices(self):
        return self.repository.list_devices()

    def get_device(self, device_id):
        return self.repository.get_device(device_id)

    def execute_action(self, device_id, action, source, parameters=None):
        device = self.repository.get_device(device_id)
        if not device:
            return None, {"code": "DEVICE_NOT_FOUND", "message": "找不到指定 Device。"}
        if not device["enabled"]:
            self._record_failure(device, action, source, "DEVICE_DISABLED")
            return None, {"code": "DEVICE_DISABLED", "message": "Device 已停用，無法控制。"}
        if action not in {"turn_on", "turn_off"}:
            self._record_failure(device, action, source, "ACTION_UNSUPPORTED")
            return None, {"code": "ACTION_UNSUPPORTED", "message": "不支援此 Device Action。"}
        result = self.adapter.execute(device, action, parameters or {})
        if not result["success"]:
            self._record_failure(device, action, source, result["code"])
            return None, result
        persisted = self.repository.persist_device_control(
            device_id=device_id,
            action=action,
            previous_state=device["status"],
            new_state=result["status"],
            source=source,
            result="success",
        )
        return {
            "device": persisted["device"],
            "simulated": result.get("simulated", True),
        }, None

    def _record_failure(self, device, action, source, error_code):
        self.repository.persist_device_control(
            device_id=device["device_id"],
            action=action,
            previous_state=device["status"],
            new_state=device["status"],
            source=source,
            result="failed",
            error_code=error_code,
        )

    def set_enabled(self, device_id, enabled, source):
        device = self.repository.get_device(device_id)
        if not device:
            return None, {"code": "DEVICE_NOT_FOUND", "message": "找不到指定 Device。"}
        action = "enable" if enabled else "disable"
        persisted = self.repository.persist_device_control(
            device_id=device_id,
            action=action,
            previous_state="enabled" if device["enabled"] else "disabled",
            new_state="enabled" if enabled else "disabled",
            source=source,
            result="success",
        )
        return {
            "device": persisted["device"],
            "simulated": True,
        }, None
