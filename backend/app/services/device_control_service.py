class MockDeviceAdapter:
    def execute(self, device, action, parameters):
        if device["connection_status"] != "online":
            return {"success": False, "code": "DEVICE_OFFLINE", "message": "Device 目前離線。"}
        if action not in device["capabilities"]:
            return {"success": False, "code": "ACTION_UNSUPPORTED", "message": "Device 不支援此 Action。"}
        return {"success": True, "status": "on" if action == "turn_on" else "off"}


class DeviceControlService:
    def __init__(self, repository, adapter=None):
        self.repository = repository
        self.adapter = adapter or MockDeviceAdapter()

    def list_devices(self):
        return self.repository.list_devices()

    def get_device(self, device_id):
        return self.repository.get_device(device_id)

    def execute_action(self, device_id, action, parameters=None):
        device = self.repository.get_device(device_id)
        if not device:
            return None, {"code": "DEVICE_NOT_FOUND", "message": "找不到指定 Device。"}
        result = self.adapter.execute(device, action, parameters or {})
        if not result["success"]:
            return None, result
        updated = self.repository.update_device(device_id, {"status": result["status"]})
        self.repository.add_history({
            "history_type": "device_control",
            "device_id": device_id,
            "action": action,
            "status": "success",
            "message": f"{updated['name']} 已{('開啟' if result['status'] == 'on' else '關閉')}。",
        })
        return updated, None

    def set_enabled(self, device_id, enabled):
        return self.repository.update_device(device_id, {"enabled": bool(enabled)})
