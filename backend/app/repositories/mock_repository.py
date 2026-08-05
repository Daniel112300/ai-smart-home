from copy import deepcopy
from datetime import datetime, timezone

from app.repositories.base_repository import BaseRepository


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class MockRepository(BaseRepository):
    def __init__(self):
        self.devices = [
            self._device(
                "living_room_light", "客廳燈", "light", "客廳", False,
                ["turn_on", "turn_off"], adapter_type="esp32_http",
                control_path_on="/light/on", control_path_off="/light/off",
                controller_http_method="POST",
                allow_simulation_when_offline=False,
            ),
            self._device(
                "bedroom_light", "臥室燈", "light", "臥室", False,
                ["turn_on", "turn_off"], adapter_type="unconfigured",
                enabled=False,
            ),
            self._device(
                "fan",
                "循環風扇",
                "fan",
                "客廳",
                False,
                ["turn_on", "turn_off"],
                adapter_type="unconfigured",
                enabled=False,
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
                controller_http_method="POST",
                allow_simulation_when_offline=False,
            ),
            self._device(
                "relay_device", "Relay Device", "relay", "未設定", False,
                ["turn_on", "turn_off"], adapter_type="unconfigured",
                enabled=False,
            ),
            self._device(
                "room_temperature", "室內溫度感測器", "sensor", "客廳", False,
                ["temperature_sensor"], adapter_type="esp32_sensor",
            ),
            self._device(
                "room_humidity", "室內濕度感測器", "sensor", "客廳", False,
                ["humidity_sensor"], adapter_type="esp32_sensor",
            ),
            self._device(
                "room_presence", "人體存在感測器", "sensor", "客廳", False,
                ["presence_sensor"], adapter_type="esp32_sensor",
            ),
        ]
        for index, device in enumerate(self.devices, start=1):
            device.update({
                "id": index,
                "device_key": device["device_id"],
                "category": (
                    "infrared"
                    if device["device_type"] == "ir_device"
                    else "sensor"
                    if device["device_type"] == "sensor"
                    else "actuator"
                ),
                "connection_type": "wired",
                "assigned_port_id": None,
                "port_key": None,
                "provisioning_source": "built_in",
                "provisioning_status": "active",
                "metadata": {},
                "provisioning_error_code": None,
                "provisioning_error_message": None,
                "skill_reference": None,
                "test_passed": True,
                "current_state": device["status"],
            })
            semantic = {
                "light": ["switch"],
                "relay": ["switch"],
                "fan": ["switch", "fan_speed"],
                "ir_device": ["switch", "infrared_ac"],
            }.get(device["device_type"], [])
            device["capabilities"] = list(dict.fromkeys(device["capabilities"] + semantic))
        self.ports = [
            self._port(1, "PORT_A", "PORT A", "gpio", 4, None,
                       ["relay_light", "relay", "fan", "other"],
                       ["switch", "dimmer", "fan_speed"], "digital_output"),
            self._port(2, "PORT_B", "PORT B", "gpio", 5, None,
                       ["relay_light", "relay", "fan", "other"],
                       ["switch", "dimmer", "fan_speed"], "pwm"),
            self._port(3, "PORT_C", "PORT C", "i2c", 8, 9,
                       ["sensor", "temperature_humidity_sensor", "other"],
                       ["temperature_sensor", "humidity_sensor", "presence_sensor"],
                       "sensor_bus"),
            self._port(4, "PORT_D", "PORT D", "rmt", 10, None,
                       ["ir_device", "other"], ["switch", "infrared_ac"], "infrared"),
        ]
        self.provisioning_history = []
        self.sensor_readings = [
            {"metric": "temperature", "value": 27.2, "unit": "°C", "recorded_at": utc_now()},
            {"metric": "humidity", "value": 63, "unit": "%", "recorded_at": utc_now()},
            {"metric": "presence", "value": True, "unit": None, "recorded_at": utc_now()},
        ]
        self.sensor_telemetry = []
        self.sensor_statuses = {
            sensor_key: {
                "sensor_device_id": sensor_key,
                "status": "unknown",
                "last_seen_at": None,
                "last_valid_reading_at": None,
                "last_error_code": None,
                "last_error_message": None,
                "consecutive_failures": 0,
                "updated_at": utc_now(),
            }
            for sensor_key in ("room_temperature", "room_humidity", "room_presence")
        }
        self.controller_statuses = {}
        self.automations = [
            self._automation(1, "high_temperature_ac_on", "高溫自動開冷氣",
                             "temperature", "greater_than", 28, "turn_on"),
            self._automation(2, "low_temperature_ac_off", "低溫自動關冷氣",
                             "temperature", "less_than", 26, "turn_off"),
            self._automation(3, "no_presence_ac_off", "無人自動關冷氣",
                             "presence", "equals", False, "turn_off"),
        ]
        self.automation_executions = []
        self.automation_execution_actions = []
        self.automation_engine_status = {
            "last_evaluation_at": None,
            "last_successful_run_at": None,
            "last_failed_run_at": None,
            "last_error_code": None,
            "scheduler_status": "not_started",
            "updated_at": utc_now(),
        }
        self.history = [
            self._history("sensor", "溫度 27.2°C", "temperature_sensor", "success"),
            self._history("automation", "高溫有人規則已檢查", None, "success"),
            self._history("ai_interaction", "查詢目前室溫", None, "success"),
            self._history("error", "ESP32-S3 尚未連線（展示模式）", None, "warning"),
        ]
        self.energy_budgets = []
        self.energy_settings = {
            "monthly_budget": 2000.0,
            "electricity_price_per_kwh": 3.5,
            "air_conditioner_power_w": 1100,
            "fan_power_w": 60,
            "light_power_w": 12,
            "billing_start_day": 1,
            "source": "mock",
        }
        self.comfort_preferences = {
            "preferred_temperature": 26.0, "preferred_humidity": 60.0,
            "sleep_temperature": 27.0, "away_temperature": 29.0,
            "auto_control": False, "auto_suggest": True,
            "source": "mock",
        }
        self.calendar_tokens = {}
        self.schedule_cache = []
        self.weather_cache = []
        self.decision_contexts = []
        self.decision_history = []
        self.ai_sessions = []
        self.ai_messages = []
        self.ai_pending_actions = []
        self.hardware_sync_logs = []
        self.voice_requests = []
        self.autonomous_events = []
        self.autonomous_settings = {
            "enabled": False, "mode": "suggest_only",
            "check_interval_seconds": 60,
            "allowed_devices": [
                "air_conditioner", "fan", "living_room_light", "bedroom_light",
            ],
            "allowed_actions": ["turn_on", "turn_off"],
            "quiet_hours_start": None, "quiet_hours_end": None,
            "minimum_confidence": 0.85, "cooldown_minutes": 30,
            "daily_maximum_actions": 10, "notify_before_action": True,
        }
        self.settings = {
            "system_mode": "auto",
            "temperature_threshold": 26,
            "language": "zh-TW",
            "api_base_url": "http://localhost:5000/api/v1",
            "authentication": "待確認",
            "notifications": "待確認",
        }
        self.auth_password_hash = None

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
        controller_http_method="GET",
        allow_simulation_when_offline=True,
        enabled=True,
    ):
        return {
            "device_id": device_id,
            "name": name,
            "device_type": device_type,
            "location": location,
            "status": "on" if is_on else "off",
            "connection_status": "unknown",
            "enabled": enabled,
            "capabilities": capabilities,
            "adapter_type": adapter_type,
            "controller_host": None,
            "controller_port": None,
            "control_path_on": control_path_on,
            "control_path_off": control_path_off,
            "status_path": "/health",
            "controller_http_method": controller_http_method,
            "timeout_seconds": 3,
            "allow_simulation_when_offline": allow_simulation_when_offline,
            "updated_at": utc_now(),
        }

    def _automation(
        self, automation_id, rule_key, name, field, operator, value, action
    ):
        return {
            "id": automation_id,
            "automation_id": automation_id,
            "rule_key": rule_key,
            "name": name,
            "description": "",
            "enabled": False,
            "trigger_type": "sensor_change",
            "conditions_json": [{
                "source": "environment", "field": field,
                "operator": operator, "value": value,
            }],
            "actions_json": [{
                "type": "device_control", "device_key": "air_conditioner",
                "action": action,
            }],
            "condition_logic": "all",
            "cooldown_seconds": 300,
            "priority": 100,
            "timezone": "Asia/Taipei",
            "start_time": None,
            "end_time": None,
            "days_of_week_json": [],
            "last_evaluated_at": None,
            "last_triggered_at": None,
            "next_run_at": None,
            "development_seed": True,
            "created_at": utc_now(),
            "updated_at": utc_now(),
        }

    def _port(
        self, port_id, port_key, display_name, interface, gpio, secondary_gpio,
        device_types, capabilities, electrical_mode,
    ):
        return {
            "id": port_id,
            "port_key": port_key,
            "display_name": display_name,
            "controller_id": "esp32_s3_primary",
            "physical_interface": interface,
            "gpio_number": gpio,
            "secondary_gpio_number": secondary_gpio,
            "supported_device_types": device_types,
            "supported_capabilities": capabilities,
            "electrical_mode": electrical_mode,
            "status": "available",
            "assigned_device_id": None,
            "metadata": {
                "development_mapping": True,
                "requires_hardware_confirmation": True,
            },
            "created_at": utc_now(),
            "updated_at": utc_now(),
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

    def get_latest_control_history(self, device_id, source=None):
        return next((
            deepcopy(item) for item in self.list_control_history()
            if item["device_id"] == device_id
            and (not source or item.get("source") == source)
        ), None)

    def list_registry_devices(self, filters):
        status = filters.get("status")
        device_type = filters.get("type")
        capability = filters.get("capability")
        search = (filters.get("search") or "").lower()
        return deepcopy([
            device for device in self.devices
            if (not status or device["provisioning_status"] == status)
            and (not device_type or device["device_type"] == device_type)
            and (not capability or capability in device["capabilities"])
            and (
                not search
                or search in device["name"].lower()
                or search in device["device_key"].lower()
            )
        ])

    def get_registry_device(self, device_id):
        return self.get_device(device_id)

    def list_ports(self, filters=None):
        filters = filters or {}
        return deepcopy([
            port for port in self.ports
            if (not filters.get("status") or port["status"] == filters["status"])
            and (
                not filters.get("device_type")
                or filters["device_type"] in port["supported_device_types"]
            )
            and (
                not filters.get("capability")
                or filters["capability"] in port["supported_capabilities"]
            )
        ])

    def get_port(self, port_key):
        return next(
            (deepcopy(port) for port in self.ports if port["port_key"] == port_key),
            None,
        )

    def find_gpio_conflict(self, port, device_id=None):
        target = {
            value for value in (port.get("gpio_number"), port.get("secondary_gpio_number"))
            if value is not None
        }
        return next(
            (
                deepcopy(item) for item in self.ports
                if item["port_key"] != port["port_key"]
                and item["status"] in {"reserved", "testing", "assigned"}
                and target.intersection({
                    value for value in (
                        item.get("gpio_number"),
                        item.get("secondary_gpio_number"),
                    )
                    if value is not None
                })
            ),
            None,
        )

    def list_device_ports(self, device_id):
        return deepcopy([
            port for port in self.ports if port["assigned_device_id"] == device_id
        ])

    def create_provisioning_draft(self, draft):
        devices_snapshot = deepcopy(self.devices)
        ports_snapshot = deepcopy(self.ports)
        history_snapshot = deepcopy(self.provisioning_history)
        try:
            if any(device["device_key"] == draft["device_key"] for device in self.devices):
                raise ValueError("Device Key 已存在。")
            port = next(item for item in self.ports if item["port_key"] == draft["port_key"])
            if port["status"] != "available":
                raise ValueError("Port 已被其他 provisioning 使用。")
            device_id = draft["device_key"]
            capabilities = list(draft["capabilities"])
            if "switch" in capabilities:
                capabilities += ["turn_on", "turn_off"]
            device = self._device(
                device_id,
                draft["name"],
                draft["device_type"],
                draft.get("metadata", {}).get("location", "未設定"),
                False,
                list(dict.fromkeys(capabilities)),
            )
            device.update({
                "id": max(item["id"] for item in self.devices) + 1,
                "device_key": device_id,
                "category": draft.get("category", "other"),
                "connection_type": draft["connection_type"],
                "assigned_port_id": port["id"],
                "port_key": port["port_key"],
                "provisioning_source": draft["provisioning_source"],
                "provisioning_status": "draft",
                "metadata": deepcopy(draft.get("metadata", {})),
                "provisioning_error_code": None,
                "provisioning_error_message": None,
                "skill_reference": None,
                "test_passed": False,
                "current_state": "off",
                "enabled": False,
                "connection_status": "unknown",
            })
            self.devices.append(device)
            port.update({
                "status": "reserved",
                "assigned_device_id": device_id,
                "updated_at": utc_now(),
            })
            self.add_provisioning_history(
                device_id, port["id"], "draft_created", "success", draft,
                {"port_status": "reserved"}, None, "Device draft 已建立。",
            )
            self.add_provisioning_history(
                device_id, port["id"], "port_reserved", "success",
                {"port_key": port["port_key"]}, {"status": "reserved"}, None,
                "Port 已暫時保留。",
            )
            return deepcopy(device)
        except Exception:
            self.devices = devices_snapshot
            self.ports = ports_snapshot
            self.provisioning_history = history_snapshot
            raise

    def begin_provisioning_test(self, device_id, request):
        device = self._mutable_device(device_id)
        port = self._mutable_port(device["assigned_port_id"])
        device.update({
            "provisioning_status": "testing",
            "provisioning_error_code": None,
            "provisioning_error_message": None,
        })
        port.update({"status": "testing", "assigned_device_id": device_id})
        self.add_provisioning_history(
            device_id, port["id"], "port_validated", "success", request,
            {"status": "testing"}, None, "Port 驗證成功。",
        )

    def reassign_provisioning_port(self, device_id, port_key):
        device = self._mutable_device(device_id)
        old_port = self._mutable_port(device["assigned_port_id"])
        new_port = next(item for item in self.ports if item["port_key"] == port_key)
        old_port.update({"status": "available", "assigned_device_id": None})
        new_port.update({"status": "reserved", "assigned_device_id": device_id})
        device.update({"assigned_port_id": new_port["id"], "port_key": port_key})
        self.add_provisioning_history(
            device_id, new_port["id"], "port_reserved", "success",
            {"port_key": port_key}, {"status": "reserved"}, None,
            "已更新並保留新的 Port。",
        )
        return deepcopy(device)

    def complete_provisioning_test(self, device_id, skill_reference, response):
        device = self._mutable_device(device_id)
        device.update({
            "skill_reference": skill_reference,
            "test_passed": True,
            "provisioning_status": "testing",
            "updated_at": utc_now(),
        })
        return deepcopy(device)

    def activate_provisioned_device(self, device_id):
        device = self._mutable_device(device_id)
        port = self._mutable_port(device["assigned_port_id"])
        if not device["test_passed"]:
            raise ValueError("Device 尚未通過測試。")
        device.update({
            "provisioning_status": "active",
            "enabled": True,
            "connection_status": "online",
            "updated_at": utc_now(),
        })
        port.update({
            "status": "assigned",
            "assigned_device_id": device_id,
            "updated_at": utc_now(),
        })
        self.add_provisioning_history(
            device_id, port["id"], "registry_activated", "success", None,
            {"status": "active"}, None, "Device 已加入 Fixed Control Channel。",
        )
        return deepcopy(device)

    def fail_provisioning(self, device_id, error_code, message):
        device = self._mutable_device(device_id)
        port = self._mutable_port(device["assigned_port_id"])
        device.update({
            "provisioning_status": "failed",
            "enabled": False,
            "test_passed": False,
            "provisioning_error_code": error_code,
            "provisioning_error_message": message,
            "updated_at": utc_now(),
        })
        port.update({
            "status": "available",
            "assigned_device_id": None,
            "updated_at": utc_now(),
        })
        self.add_provisioning_history(
            device_id, port["id"], "failed", "failed", None, None,
            error_code, message,
        )
        return deepcopy(device)

    def cancel_provisioning(self, device_id):
        device = self._mutable_device(device_id)
        port = self._mutable_port(device["assigned_port_id"])
        device.update({
            "provisioning_status": "disabled",
            "enabled": False,
            "updated_at": utc_now(),
        })
        port.update({
            "status": "available",
            "assigned_device_id": None,
            "updated_at": utc_now(),
        })
        self.add_provisioning_history(
            device_id, port["id"], "cancelled", "success", None, None,
            None, "Device provisioning 已取消。",
        )
        return deepcopy(device)

    def add_provisioning_history(
        self, device_id, port_id, step, status, request, response,
        error_code, message,
    ):
        entry = {
            "id": len(self.provisioning_history) + 1,
            "device_id": device_id,
            "port_id": port_id,
            "step": step,
            "status": status,
            "request": deepcopy(request),
            "response": deepcopy(response),
            "error_code": error_code,
            "message": message,
            "created_at": utc_now(),
        }
        self.provisioning_history.append(entry)
        return deepcopy(entry)

    def list_provisioning_history(self, device_id):
        return deepcopy([
            item for item in self.provisioning_history
            if item["device_id"] == device_id
        ])

    def _mutable_device(self, device_id):
        return next(item for item in self.devices if item["device_id"] == device_id)

    def _mutable_port(self, port_id):
        return next(item for item in self.ports if item["id"] == port_id)

    def list_sensor_readings(self):
        return deepcopy(self.sensor_telemetry or self.sensor_readings)

    def persist_sensor_readings(self, readings):
        inserted = []
        duplicates = []
        for reading in readings:
            if any(
                item.get("idempotency_key") == reading["idempotency_key"]
                for item in self.sensor_telemetry
            ):
                duplicates.append(reading["sensor_key"])
                continue
            stored = {
                "id": len(self.sensor_telemetry) + 1,
                **deepcopy(reading),
                "received_at": reading.get("received_at") or utc_now(),
            }
            self.sensor_telemetry.insert(0, stored)
            inserted.append(stored)
            status = self.sensor_statuses[reading["device_id"]]
            status.update({
                "status": "online" if reading["quality"] != "invalid" else "invalid",
                "last_seen_at": reading["measured_at"],
                "last_valid_reading_at": (
                    reading["measured_at"]
                    if reading["quality"] != "invalid"
                    else status["last_valid_reading_at"]
                ),
                "last_error_code": (
                    None if reading["quality"] != "invalid"
                    else reading.get("error_code", "SENSOR_VALUE_OUT_OF_RANGE")
                ),
                "last_error_message": reading.get("error_message"),
                "consecutive_failures": (
                    0 if reading["quality"] != "invalid"
                    else status["consecutive_failures"] + 1
                ),
                "updated_at": utc_now(),
            })
        return {"inserted": deepcopy(inserted), "duplicates": duplicates}

    def list_sensor_telemetry(self, filters=None, limit=500):
        filters = filters or {}
        items = self.sensor_telemetry
        return deepcopy([
            item for item in items
            if (not filters.get("sensor_key") or item["sensor_key"] == filters["sensor_key"])
            and (
                not filters.get("capability")
                or item["capability_key"] == filters["capability"]
            )
            and (not filters.get("quality") or item["quality"] == filters["quality"])
            and (not filters.get("source") or item["source"] == filters["source"])
            and (
                not filters.get("controller_id")
                or item["controller_id"] == filters["controller_id"]
            )
            and (
                not filters.get("start")
                or item["measured_at"] >= filters["start"]
            )
            and (
                not filters.get("end")
                or item["measured_at"] <= filters["end"]
            )
        ][:limit])

    def get_latest_sensor_reading(self, sensor_key, valid_only=True):
        return next(
            (
                deepcopy(item) for item in self.sensor_telemetry
                if item["sensor_key"] == sensor_key
                and (not valid_only or item["quality"] in {"good", "degraded"})
            ),
            None,
        )

    def list_sensor_statuses(self):
        return deepcopy(list(self.sensor_statuses.values()))

    def update_sensor_failure(self, sensor_key, code, message, status="offline"):
        if sensor_key not in self.sensor_statuses:
            return
        sensor_status = self.sensor_statuses[sensor_key]
        sensor_status.update({
            "status": status,
            "last_error_code": code,
            "last_error_message": message,
            "consecutive_failures": sensor_status["consecutive_failures"] + 1,
            "updated_at": utc_now(),
        })

    def update_controller_status(self, controller):
        existing = self.controller_statuses.get(controller["controller_id"], {})
        existing.update(deepcopy(controller))
        existing["updated_at"] = utc_now()
        self.controller_statuses[controller["controller_id"]] = existing
        return deepcopy(existing)

    def get_controller_status(self, controller_id):
        return deepcopy(self.controller_statuses.get(controller_id))

    def add_system_event(self, event_type, severity, message):
        return self.add_history({
            "history_type": "error",
            "event_type": event_type,
            "severity": severity,
            "message": message,
            "device_id": None,
            "status": severity,
        })

    def list_automation_rules(self, filters=None):
        filters = filters or {}
        items = self.automations
        if "enabled" in filters:
            items = [item for item in items if item["enabled"] == filters["enabled"]]
        if filters.get("trigger_type"):
            items = [
                item for item in items
                if item["trigger_type"] == filters["trigger_type"]
            ]
        return deepcopy(sorted(items, key=lambda item: (item["priority"], item["id"])))

    def get_automation_rule(self, rule_id):
        return next((
            deepcopy(item) for item in self.automations if item["id"] == rule_id
        ), None)

    def create_automation_rule(self, rule):
        next_id = max((item["id"] for item in self.automations), default=0) + 1
        item = {
            **deepcopy(rule), "id": next_id, "automation_id": next_id,
            "rule_key": rule.get("rule_key") or f"rule_{next_id}",
            "last_evaluated_at": None, "last_triggered_at": None,
            "created_at": utc_now(), "updated_at": utc_now(),
        }
        self.automations.append(item)
        return deepcopy(item)

    def update_automation_rule(self, rule_id, rule):
        for item in self.automations:
            if item["id"] == rule_id:
                item.update(deepcopy(rule))
                item["updated_at"] = utc_now()
                return deepcopy(item)
        return None

    def delete_automation_rule(self, rule_id):
        before = len(self.automations)
        self.automations = [item for item in self.automations if item["id"] != rule_id]
        return len(self.automations) < before

    def set_automation_enabled(self, rule_id, enabled):
        for item in self.automations:
            if item["id"] == rule_id:
                item["enabled"] = enabled
                item["updated_at"] = utc_now()
                return deepcopy(item)
        return None

    def touch_automation_evaluated(self, rule_id, timestamp):
        rule = self.get_automation_rule(rule_id)
        return self.update_automation_rule(
            rule_id, {**rule, "last_evaluated_at": timestamp}
        ) if rule else None

    def touch_automation_triggered(self, rule_id, timestamp):
        rule = self.get_automation_rule(rule_id)
        return self.update_automation_rule(
            rule_id, {**rule, "last_triggered_at": timestamp}
        ) if rule else None

    def create_automation_execution(self, execution):
        item = {
            **deepcopy(execution), "id": len(self.automation_executions) + 1,
        }
        self.automation_executions.insert(0, item)
        return deepcopy(item)

    def complete_automation_execution(
        self, execution_id, status, completed_at, error_code, message
    ):
        for item in self.automation_executions:
            if item["id"] == execution_id:
                item.update({
                    "status": status, "completed_at": completed_at,
                    "error_code": error_code, "message": message,
                })
                return deepcopy(item)
        return None

    def create_automation_execution_action(self, action):
        item = {
            **deepcopy(action), "id": len(self.automation_execution_actions) + 1,
            "created_at": utc_now(),
        }
        self.automation_execution_actions.append(item)
        return deepcopy(item)

    def list_automation_executions(self, filters=None):
        filters = filters or {}
        items = self.automation_executions
        for field in ("rule_id", "status", "trigger_type", "error_code"):
            if filters.get(field) is not None:
                items = [item for item in items if item.get(field) == filters[field]]
        if filters.get("device_id"):
            execution_ids = {
                item["execution_id"] for item in self.automation_execution_actions
                if item["device_id"] == filters["device_id"]
            }
            items = [item for item in items if item["id"] in execution_ids]
        return deepcopy(items)

    def count_running_automation_executions(self):
        return sum(item["status"] == "running" for item in self.automation_executions)

    def update_automation_engine_status(self, updates):
        self.automation_engine_status.update({
            key: value for key, value in deepcopy(updates).items() if value is not None
        })
        self.automation_engine_status["updated_at"] = utc_now()
        return deepcopy(self.automation_engine_status)

    def get_automation_engine_status(self):
        return deepcopy(self.automation_engine_status)

    def list_automations(self):
        return self.list_automation_rules()

    def update_automation(self, automation_id, enabled):
        return self.set_automation_enabled(automation_id, enabled)

    def list_history(self):
        return deepcopy(self.history)

    def get_settings(self):
        return deepcopy(self.settings)

    def update_settings(self, updates):
        allowed = {"system_mode", "temperature_threshold", "language"}
        self.settings.update({key: value for key, value in updates.items() if key in allowed})
        return deepcopy(self.settings)

    def get_auth_password_hash(self):
        return self.auth_password_hash

    def set_auth_password_hash(self, password_hash):
        self.auth_password_hash = password_hash

    def get_current_energy_budget(self):
        return deepcopy(self.energy_budgets[-1]) if self.energy_budgets else None

    def get_comfort_preferences(self):
        return deepcopy(self.comfort_preferences)

    def update_comfort_preferences(self, updates):
        self.comfort_preferences.update(deepcopy(updates))
        return self.get_comfort_preferences()

    def get_energy_settings(self):
        return deepcopy(self.energy_settings)

    def update_energy_settings(self, updates):
        self.energy_settings.update(deepcopy(updates))
        return self.get_energy_settings()

    def get_energy_usage_for_period(self, start_at, end_at):
        return {"usage_kwh": 0.0, "source": "mock"}

    def get_calendar_token(self, provider):
        return deepcopy(self.calendar_tokens.get(provider))

    def save_calendar_token(self, token):
        self.calendar_tokens[token["provider"]] = deepcopy(token)
        return self.get_calendar_token(token["provider"])

    def cache_schedule(self, schedule):
        self.schedule_cache.append(deepcopy(schedule))
        return deepcopy(schedule)

    def cache_weather(self, weather):
        self.weather_cache.append(deepcopy(weather))
        return deepcopy(weather)

    def save_decision_context(self, context):
        item = {
            **deepcopy(context),
            "id": len(self.decision_contexts) + 1,
        }
        self.decision_contexts.append(item)
        return deepcopy(item)

    def save_decision_history(self, context, decision):
        item = {
            **deepcopy(decision),
            "id": len(self.decision_history) + 1,
            "input": deepcopy(context),
        }
        self.decision_history.insert(0, item)
        return deepcopy(item)

    def get_latest_decision(self):
        return deepcopy(self.decision_history[0]) if self.decision_history else None

    def list_decision_history(self, limit=100):
        return deepcopy(self.decision_history[:limit])

    def create_ai_session(self, title):
        from uuid import uuid4
        item = {
            "session_id": uuid4().hex, "title": title, "status": "active",
            "created_at": utc_now(), "updated_at": utc_now(),
        }
        self.ai_sessions.insert(0, item)
        return deepcopy(item)

    def get_ai_session(self, session_id):
        return deepcopy(next(
            (item for item in self.ai_sessions if item["session_id"] == session_id),
            None,
        ))

    def list_ai_sessions(self):
        return deepcopy(self.ai_sessions)

    def add_ai_message(self, session_id, role, content, metadata=None):
        item = {
            "id": len(self.ai_messages) + 1, "session_id": session_id,
            "role": role, "content": content, "created_at": utc_now(),
            **(metadata or {}),
        }
        self.ai_messages.append(item)
        session = next(
            (entry for entry in self.ai_sessions if entry["session_id"] == session_id),
            None,
        )
        if session:
            session["updated_at"] = item["created_at"]
        return deepcopy(item)

    def list_ai_messages(self, session_id):
        return deepcopy([
            item for item in self.ai_messages if item["session_id"] == session_id
        ])

    def create_pending_action(self, action):
        item = {**deepcopy(action), "created_at": utc_now(), "updated_at": utc_now()}
        self.ai_pending_actions.append(item)
        return deepcopy(item)

    def get_pending_action(self, action_id):
        return deepcopy(next(
            (item for item in self.ai_pending_actions if item["action_id"] == action_id),
            None,
        ))

    def list_pending_actions(self, session_id=None):
        items = self.ai_pending_actions
        if session_id:
            items = [item for item in items if item["session_id"] == session_id]
        return deepcopy([item for item in items if item["status"] == "pending"])

    def update_pending_action(self, action_id, updates):
        item = next(
            (entry for entry in self.ai_pending_actions if entry["action_id"] == action_id),
            None,
        )
        if not item:
            return None
        item.update(deepcopy(updates))
        item["updated_at"] = utc_now()
        return deepcopy(item)

    def add_hardware_sync_log(self, entry):
        item = {"id": len(self.hardware_sync_logs) + 1, **deepcopy(entry),
                "created_at": utc_now()}
        self.hardware_sync_logs.insert(0, item)
        return deepcopy(item)

    def add_voice_request(self, entry):
        item = {"id": len(self.voice_requests) + 1, **deepcopy(entry),
                "created_at": utc_now()}
        self.voice_requests.insert(0, item)
        return deepcopy(item)

    def get_autonomous_settings(self):
        return deepcopy(self.autonomous_settings)

    def update_autonomous_settings(self, updates):
        self.autonomous_settings.update(deepcopy(updates))
        return self.get_autonomous_settings()

    def add_autonomous_event(self, event):
        if any(item["event_key"] == event["event_key"] for item in self.autonomous_events):
            return None
        item = {"id": len(self.autonomous_events) + 1, **deepcopy(event),
                "created_at": utc_now()}
        self.autonomous_events.insert(0, item)
        return deepcopy(item)

    def list_autonomous_events(self, limit=100):
        return deepcopy(self.autonomous_events[:limit])

    def count_autonomous_actions_today(self):
        today = utc_now()[:10]
        return sum(
            item.get("status") == "executed"
            and str(item.get("created_at", "")).startswith(today)
            for item in self.autonomous_events
        )
