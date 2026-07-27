from copy import deepcopy
from datetime import datetime, timezone

from app.repositories.base_repository import BaseRepository


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class MockRepository(BaseRepository):
    def __init__(self):
        self.devices = [
            self._device("living_room_light", "客廳燈", "light", "客廳", False, ["turn_on", "turn_off"]),
            self._device("bedroom_light", "臥室燈", "light", "臥室", False, ["turn_on", "turn_off"]),
            self._device(
                "fan",
                "循環風扇",
                "fan",
                "客廳",
                True,
                ["turn_on", "turn_off"],
                adapter_type="esp32_http",
                control_path_on="/fan/on",
                control_path_off="/fan/off",
            ),
            self._device(
                "air_conditioner",
                "冷氣",
                "ir_device",
                "客廳",
                False,
                ["turn_on", "turn_off", "set_temperature"],
                adapter_type="esp32_http",
                control_path_on="/ac/on",
                control_path_off="/ac/off",
            ),
            self._device("relay_device", "Relay Device", "relay", "設備區", False, ["turn_on", "turn_off"]),
        ]
        self.sensor_readings = [
            {"metric": "temperature", "value": 27.2, "unit": "°C", "recorded_at": utc_now()},
            {"metric": "humidity", "value": 63, "unit": "%", "recorded_at": utc_now()},
            {"metric": "presence", "value": True, "unit": None, "recorded_at": utc_now()},
        ]
        self.automations = [
            self._automation(1, "高溫有人自動開冷氣", "presence = true", "temperature > 26", "開啟冷氣", True),
            self._automation(2, "無人自動關冷氣", "presence = false", "air_conditioner = on", "關閉冷氣", True),
            self._automation(3, "低溫自動關冷氣", "temperature < 25", "air_conditioner = on", "關閉冷氣", True),
        ]
        self.history = [
            self._history("sensor", "溫度 27.2°C", "temperature_sensor", "success"),
            self._history("automation", "高溫有人規則已檢查", None, "success"),
            self._history("ai_interaction", "查詢目前室溫", None, "success"),
            self._history("error", "ESP32-S3 尚未連線（展示模式）", None, "warning"),
        ]
        self.settings = {
            "system_mode": "auto",
            "temperature_threshold": 26,
            "language": "zh-TW",
            "api_base_url": "http://localhost:5000/api/v1",
            "authentication": "待確認",
            "notifications": "待確認",
        }

    def _device(
        self,
        device_id,
        name,
        device_type,
        location,
        is_on,
        capabilities,
        adapter_type="mock",
        control_path_on="/device/on",
        control_path_off="/device/off",
    ):
        return {
            "device_id": device_id,
            "name": name,
            "device_type": device_type,
            "location": location,
            "status": "on" if is_on else "off",
            "connection_status": "online",
            "enabled": True,
            "capabilities": capabilities,
            "adapter_type": adapter_type,
            "controller_host": None,
            "controller_port": None,
            "control_path_on": control_path_on,
            "control_path_off": control_path_off,
            "status_path": "/health",
            "controller_http_method": "GET",
            "timeout_seconds": 3,
            "allow_simulation_when_offline": True,
            "updated_at": utc_now(),
        }

    def _automation(self, automation_id, name, trigger, condition, action, enabled):
        return {
            "automation_id": automation_id,
            "name": name,
            "trigger": trigger,
            "condition": condition,
            "action": action,
            "enabled": enabled,
            "last_result": "尚未執行",
        }

    def _history(self, history_type, message, device_id, status):
        return {
            "history_type": history_type,
            "message": message,
            "device_id": device_id,
            "status": status,
            "created_at": utc_now(),
        }

    def list_devices(self):
        return deepcopy(self.devices)

    def get_device(self, device_id):
        return next((deepcopy(item) for item in self.devices if item["device_id"] == device_id), None)

    def update_device(self, device_id, updates):
        for device in self.devices:
            if device["device_id"] == device_id:
                device.update(updates)
                device["updated_at"] = utc_now()
                return deepcopy(device)
        return None

    def add_history(self, entry):
        entry = {**entry, "created_at": utc_now()}
        self.history.insert(0, entry)
        return deepcopy(entry)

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
        device = self.get_device(device_id)
        if result == "success":
            updates = (
                {"enabled": new_state == "enabled"}
                if action in {"enable", "disable"}
                else {"status": new_state}
            )
            device = self.update_device(device_id, updates)
        history = {
            "history_type": "device_control",
            "device_id": device_id,
            "action": action,
            "previous_state": previous_state,
            "new_state": new_state,
            "source": source,
            "result": result,
            "status": result,
            "error_code": error_code,
            "message": message or self._control_message(device["name"], action, result),
            "adapter_type": adapter_type,
            "simulated": simulated,
            "controller_status": controller_status,
            "created_at": utc_now(),
        }
        self.history.insert(0, history)
        return {"device": deepcopy(device), "history": deepcopy(history)}

    def _control_message(self, device_name, action, result):
        action_labels = {
            "turn_on": "開啟",
            "turn_off": "關閉",
            "enable": "啟用",
            "disable": "停用",
        }
        outcome = "成功" if result == "success" else "失敗"
        return f"{device_name}{action_labels.get(action, action)}{outcome}。"

    def list_control_history(self, limit=100):
        controls = [
            entry for entry in self.history
            if entry["history_type"] == "device_control"
        ]
        return deepcopy(controls[:limit])

    def list_sensor_readings(self):
        return deepcopy(self.sensor_readings)

    def list_automations(self):
        return deepcopy(self.automations)

    def update_automation(self, automation_id, enabled):
        for automation in self.automations:
            if automation["automation_id"] == automation_id:
                automation["enabled"] = enabled
                return deepcopy(automation)
        return None

    def list_history(self):
        return deepcopy(self.history)

    def get_settings(self):
        return deepcopy(self.settings)

    def update_settings(self, updates):
        allowed = {"system_mode", "temperature_threshold", "language"}
        self.settings.update({key: value for key, value in updates.items() if key in allowed})
        return deepcopy(self.settings)
