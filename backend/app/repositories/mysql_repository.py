import json

import mysql.connector

from app.repositories.base_repository import BaseRepository


class MySqlRepository(BaseRepository):
    def __init__(self, config):
        self.connection_config = {
            "host": config["DB_HOST"],
            "port": config["DB_PORT"],
            "database": config["DB_NAME"],
            "user": config["DB_USER"],
            "password": config["DB_PASSWORD"],
        }

    def connection(self):
        return mysql.connector.connect(**self.connection_config)

    def health_check(self):
        connection = self.connection()
        try:
            return connection.is_connected()
        finally:
            connection.close()

    def list_devices(self):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, device_id, device_key, name, device_type, category, "
                "connection_type, location, assigned_port_id, provisioning_source, "
                "provisioning_status, metadata_json, provisioning_error_code, "
                "provisioning_error_message, skill_reference, test_passed, "
                "COALESCE(current_state, status) AS status, "
                "connection_status, enabled, adapter_type, controller_host, "
                "controller_port, control_path_on, control_path_off, status_path, "
                "controller_http_method, timeout_seconds, "
                "allow_simulation_when_offline, updated_at "
                "FROM devices ORDER BY name"
            )
            devices = cursor.fetchall()
            for device in devices:
                device["capabilities"] = self._capabilities(connection, device["device_id"])
                device["current_state"] = device["status"]
                device["metadata"] = self._json_value(device.pop("metadata_json", None), {})
                device["port_key"] = self._port_key(connection, device["assigned_port_id"])
            return devices

    def _capabilities(self, connection, device_id):
        cursor = connection.cursor()
        cursor.execute(
            "SELECT capability_key FROM device_capabilities WHERE device_id = %s",
            (device_id,),
        )
        return [row[0] for row in cursor.fetchall()]

    def _port_key(self, connection, port_id):
        if not port_id:
            return None
        cursor = connection.cursor()
        cursor.execute("SELECT port_key FROM ports WHERE id = %s", (port_id,))
        row = cursor.fetchone()
        return row[0] if row else None

    @staticmethod
    def _json_value(value, default):
        if value is None:
            return default
        return json.loads(value) if isinstance(value, str) else value

    def get_device(self, device_id):
        return next((item for item in self.list_devices() if item["device_id"] == device_id), None)

    def update_device(self, device_id, updates):
        allowed = {"status", "enabled", "connection_status"}
        values = {key: value for key, value in updates.items() if key in allowed}
        if not values:
            return self.get_device(device_id)
        assignments = ", ".join(f"{key} = %s" for key in values)
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                f"UPDATE devices SET {assignments}, updated_at = UTC_TIMESTAMP(6) WHERE device_id = %s",
                (*values.values(), device_id),
            )
            connection.commit()
        return self.get_device(device_id)

    def add_history(self, entry):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO control_history "
                "(device_id, action, result_status, message, created_at) "
                "VALUES (%s, %s, %s, %s, UTC_TIMESTAMP(6))",
                (
                    entry.get("device_id"),
                    entry.get("action"),
                    entry.get("status"),
                    entry.get("message"),
                ),
            )
            connection.commit()
        return entry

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
        with self.connection() as connection:
            cursor = connection.cursor()
            try:
                if result == "success" and action in {"enable", "disable"}:
                    cursor.execute(
                        "UPDATE devices SET enabled = %s, updated_at = UTC_TIMESTAMP(6) "
                        "WHERE device_id = %s",
                        (action == "enable", device_id),
                    )
                elif result == "success":
                    cursor.execute(
                        "UPDATE devices SET current_state = %s, status = %s, "
                        "updated_at = UTC_TIMESTAMP(6) WHERE device_id = %s",
                        (new_state, new_state, device_id),
                    )
                cursor.execute(
                    "INSERT INTO control_history "
                    "(device_id, action, previous_state, new_state, source, result, "
                    "result_status, error_code, message, adapter_type, simulated, "
                    "controller_status, created_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
                    "UTC_TIMESTAMP(6))",
                    (
                        device_id,
                        action,
                        previous_state,
                        new_state,
                        source,
                        result,
                        result,
                        error_code,
                        message or self._control_message(device_id, action, result),
                        adapter_type,
                        simulated,
                        controller_status,
                    ),
                )
                connection.commit()
            except Exception:
                connection.rollback()
                raise
        return {
            "device": self.get_device(device_id),
            "history": self.list_control_history(limit=1)[0],
        }

    def _control_message(self, device_id, action, result):
        action_labels = {
            "turn_on": "開啟",
            "turn_off": "關閉",
            "enable": "啟用",
            "disable": "停用",
        }
        outcome = "成功" if result == "success" else "失敗"
        return f"{device_id} {action_labels.get(action, action)}{outcome}。"

    def list_control_history(self, limit=100):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT control_history_id, 'device_control' AS history_type, "
                "device_id, action, previous_state, new_state, source, result, "
                "result AS status, error_code, message, adapter_type, simulated, "
                "controller_status, created_at "
                "FROM control_history ORDER BY created_at DESC, control_history_id DESC "
                "LIMIT %s",
                (limit,),
            )
            return cursor.fetchall()

    def list_registry_devices(self, filters):
        devices = self.list_devices()
        status = filters.get("status")
        device_type = filters.get("type")
        capability = filters.get("capability")
        search = (filters.get("search") or "").lower()
        return [
            device for device in devices
            if (not status or device["provisioning_status"] == status)
            and (not device_type or device["device_type"] == device_type)
            and (not capability or capability in device["capabilities"])
            and (
                not search
                or search in device["name"].lower()
                or search in device["device_key"].lower()
            )
        ]

    def get_registry_device(self, device_id):
        return self.get_device(device_id)

    def list_ports(self, filters=None):
        filters = filters or {}
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, port_key, display_name, controller_id, physical_interface, "
                "gpio_number, secondary_gpio_number, supported_device_types_json, "
                "supported_capabilities_json, electrical_mode, status, assigned_device_id, "
                "metadata_json, created_at, updated_at FROM ports ORDER BY port_key"
            )
            ports = [self._public_port(row) for row in cursor.fetchall()]
        return [
            port for port in ports
            if (not filters.get("status") or port["status"] == filters["status"])
            and (
                not filters.get("device_type")
                or filters["device_type"] in port["supported_device_types"]
            )
            and (
                not filters.get("capability")
                or filters["capability"] in port["supported_capabilities"]
            )
        ]

    def get_port(self, port_key):
        return next(
            (port for port in self.list_ports() if port["port_key"] == port_key),
            None,
        )

    def _public_port(self, row):
        row["supported_device_types"] = self._json_value(
            row.pop("supported_device_types_json"), []
        )
        row["supported_capabilities"] = self._json_value(
            row.pop("supported_capabilities_json"), []
        )
        row["metadata"] = self._json_value(row.pop("metadata_json"), {})
        return row

    def find_gpio_conflict(self, port, device_id=None):
        gpio_numbers = [
            value for value in (port.get("gpio_number"), port.get("secondary_gpio_number"))
            if value is not None
        ]
        if not gpio_numbers:
            return None
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            placeholders = ", ".join(["%s"] * len(gpio_numbers))
            cursor.execute(
                "SELECT p.port_key, p.assigned_device_id FROM ports p "
                f"WHERE p.port_key <> %s AND p.status IN ('reserved', 'testing', 'assigned') "
                f"AND (p.gpio_number IN ({placeholders}) "
                f"OR p.secondary_gpio_number IN ({placeholders})) LIMIT 1",
                (port["port_key"], *gpio_numbers, *gpio_numbers),
            )
            return cursor.fetchone()

    def list_device_ports(self, device_id):
        if not device_id:
            return []
        return [
            port for port in self.list_ports()
            if port.get("assigned_device_id") == device_id
        ]

    def create_provisioning_draft(self, draft):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT id, status, assigned_device_id FROM ports "
                    "WHERE port_key = %s FOR UPDATE",
                    (draft["port_key"],),
                )
                port = cursor.fetchone()
                if not port or port["status"] != "available":
                    raise ValueError("Port 已被其他 provisioning 使用。")
                cursor.execute(
                    "SELECT device_id FROM devices WHERE device_key = %s",
                    (draft["device_key"],),
                )
                if cursor.fetchone():
                    raise ValueError("Device Key 已存在。")
                cursor.execute(
                    "INSERT INTO devices "
                    "(device_id, device_key, name, device_type, category, connection_type, "
                    "location, status, current_state, connection_status, enabled, "
                    "adapter_type, assigned_port_id, provisioning_source, "
                    "provisioning_status, metadata_json, test_passed, created_at, updated_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, 'off', 'off', 'unknown', "
                    "FALSE, 'mock', %s, %s, 'draft', %s, FALSE, "
                    "UTC_TIMESTAMP(6), UTC_TIMESTAMP(6))",
                    (
                        draft["device_key"],
                        draft["device_key"],
                        draft["name"],
                        draft["device_type"],
                        draft.get("category", "other"),
                        draft["connection_type"],
                        draft.get("metadata", {}).get("location", "未設定"),
                        port["id"],
                        draft["provisioning_source"],
                        json.dumps(draft.get("metadata", {}), ensure_ascii=False),
                    ),
                )
                for capability in draft["capabilities"]:
                    cursor.execute(
                        "INSERT INTO device_capabilities "
                        "(device_id, capability_key, properties_json) "
                        "VALUES (%s, %s, JSON_OBJECT())",
                        (draft["device_key"], capability),
                    )
                if "switch" in draft["capabilities"]:
                    for action in ("turn_on", "turn_off"):
                        cursor.execute(
                            "INSERT IGNORE INTO device_capabilities "
                            "(device_id, capability_key, properties_json) "
                            "VALUES (%s, %s, JSON_OBJECT())",
                            (draft["device_key"], action),
                        )
                cursor.execute(
                    "UPDATE ports SET status = 'reserved', assigned_device_id = %s, "
                    "updated_at = UTC_TIMESTAMP(6) WHERE id = %s",
                    (draft["device_key"], port["id"]),
                )
                self._insert_provisioning_history(
                    cursor, draft["device_key"], port["id"], "draft_created", "success",
                    draft, {"port_status": "reserved"}, None, "Device draft 已建立。",
                )
                self._insert_provisioning_history(
                    cursor, draft["device_key"], port["id"], "port_reserved", "success",
                    {"port_key": draft["port_key"]}, {"status": "reserved"}, None,
                    "Port 已暫時保留。",
                )
                connection.commit()
            except Exception:
                connection.rollback()
                raise
        return self.get_registry_device(draft["device_key"])

    def begin_provisioning_test(self, device_id, request):
        with self.connection() as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "SELECT assigned_port_id FROM devices WHERE device_id = %s FOR UPDATE",
                    (device_id,),
                )
                port_id = cursor.fetchone()[0]
                cursor.execute(
                    "UPDATE devices SET provisioning_status = 'testing', "
                    "provisioning_error_code = NULL, provisioning_error_message = NULL, "
                    "updated_at = UTC_TIMESTAMP(6) WHERE device_id = %s",
                    (device_id,),
                )
                cursor.execute(
                    "UPDATE ports SET status = 'testing', assigned_device_id = %s, "
                    "updated_at = UTC_TIMESTAMP(6) "
                    "WHERE id = %s",
                    (device_id, port_id),
                )
                self._insert_provisioning_history(
                    cursor, device_id, port_id, "port_validated", "success",
                    request, {"status": "testing"}, None, "Port 驗證成功。",
                )
                connection.commit()
            except Exception:
                connection.rollback()
                raise

    def reassign_provisioning_port(self, device_id, port_key):
        with self.connection() as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "SELECT assigned_port_id FROM devices WHERE device_id = %s FOR UPDATE",
                    (device_id,),
                )
                old_port_id = cursor.fetchone()[0]
                cursor.execute(
                    "SELECT id, status FROM ports WHERE port_key = %s FOR UPDATE",
                    (port_key,),
                )
                new_port = cursor.fetchone()
                if not new_port or new_port[1] != "available":
                    raise ValueError("新 Port 已不可用。")
                cursor.execute(
                    "UPDATE ports SET status = 'available', assigned_device_id = NULL, "
                    "updated_at = UTC_TIMESTAMP(6) WHERE id = %s",
                    (old_port_id,),
                )
                cursor.execute(
                    "UPDATE ports SET status = 'reserved', assigned_device_id = %s, "
                    "updated_at = UTC_TIMESTAMP(6) WHERE id = %s",
                    (device_id, new_port[0]),
                )
                cursor.execute(
                    "UPDATE devices SET assigned_port_id = %s, updated_at = UTC_TIMESTAMP(6) "
                    "WHERE device_id = %s",
                    (new_port[0], device_id),
                )
                self._insert_provisioning_history(
                    cursor, device_id, new_port[0], "port_reserved", "success",
                    {"port_key": port_key}, {"status": "reserved"}, None,
                    "已更新並保留新的 Port。",
                )
                connection.commit()
            except Exception:
                connection.rollback()
                raise
        return self.get_registry_device(device_id)

    def complete_provisioning_test(self, device_id, skill_reference, response):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE devices SET skill_reference = %s, test_passed = TRUE, "
                "provisioning_status = 'testing', updated_at = UTC_TIMESTAMP(6) "
                "WHERE device_id = %s",
                (skill_reference, device_id),
            )
            connection.commit()
        return self.get_registry_device(device_id)

    def activate_provisioned_device(self, device_id):
        with self.connection() as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "SELECT assigned_port_id, test_passed FROM devices "
                    "WHERE device_id = %s FOR UPDATE",
                    (device_id,),
                )
                row = cursor.fetchone()
                if not row or not row[1]:
                    raise ValueError("Device 尚未通過測試。")
                cursor.execute(
                    "UPDATE devices SET provisioning_status = 'active', enabled = TRUE, "
                    "connection_status = 'online', updated_at = UTC_TIMESTAMP(6) "
                    "WHERE device_id = %s",
                    (device_id,),
                )
                cursor.execute(
                    "UPDATE ports SET status = 'assigned', assigned_device_id = %s, "
                    "updated_at = UTC_TIMESTAMP(6) WHERE id = %s",
                    (device_id, row[0]),
                )
                self._insert_provisioning_history(
                    cursor, device_id, row[0], "registry_activated", "success",
                    None, {"status": "active"}, None,
                    "Device 已加入 Fixed Control Channel。",
                )
                connection.commit()
            except Exception:
                connection.rollback()
                raise
        return self.get_registry_device(device_id)

    def fail_provisioning(self, device_id, error_code, message):
        with self.connection() as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "SELECT assigned_port_id FROM devices WHERE device_id = %s FOR UPDATE",
                    (device_id,),
                )
                row = cursor.fetchone()
                port_id = row[0] if row else None
                cursor.execute(
                    "UPDATE devices SET provisioning_status = 'failed', enabled = FALSE, "
                    "test_passed = FALSE, provisioning_error_code = %s, "
                    "provisioning_error_message = %s, updated_at = UTC_TIMESTAMP(6) "
                    "WHERE device_id = %s",
                    (error_code, message, device_id),
                )
                if port_id:
                    cursor.execute(
                        "UPDATE ports SET status = 'available', assigned_device_id = NULL, "
                        "updated_at = UTC_TIMESTAMP(6) WHERE id = %s",
                        (port_id,),
                    )
                self._insert_provisioning_history(
                    cursor, device_id, port_id, "failed", "failed", None, None,
                    error_code, message,
                )
                connection.commit()
            except Exception:
                connection.rollback()
                raise
        return self.get_registry_device(device_id)

    def cancel_provisioning(self, device_id):
        with self.connection() as connection:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "SELECT assigned_port_id FROM devices WHERE device_id = %s FOR UPDATE",
                    (device_id,),
                )
                row = cursor.fetchone()
                port_id = row[0] if row else None
                cursor.execute(
                    "UPDATE devices SET provisioning_status = 'disabled', enabled = FALSE, "
                    "updated_at = UTC_TIMESTAMP(6) WHERE device_id = %s",
                    (device_id,),
                )
                if port_id:
                    cursor.execute(
                        "UPDATE ports SET status = 'available', assigned_device_id = NULL, "
                        "updated_at = UTC_TIMESTAMP(6) WHERE id = %s",
                        (port_id,),
                    )
                self._insert_provisioning_history(
                    cursor, device_id, port_id, "cancelled", "success", None, None,
                    None, "Device provisioning 已取消。",
                )
                connection.commit()
            except Exception:
                connection.rollback()
                raise
        return self.get_registry_device(device_id)

    def add_provisioning_history(
        self, device_id, port_id, step, status, request, response,
        error_code, message,
    ):
        with self.connection() as connection:
            cursor = connection.cursor()
            self._insert_provisioning_history(
                cursor, device_id, port_id, step, status, request, response,
                error_code, message,
            )
            connection.commit()

    def _insert_provisioning_history(
        self, cursor, device_id, port_id, step, status, request, response,
        error_code, message,
    ):
        cursor.execute(
            "INSERT INTO device_provisioning_history "
            "(device_id, port_id, step, status, request_json, response_json, "
            "error_code, message, created_at) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, UTC_TIMESTAMP(6))",
            (
                device_id,
                port_id,
                step,
                status,
                json.dumps(request, ensure_ascii=False) if request is not None else None,
                json.dumps(response, ensure_ascii=False) if response is not None else None,
                error_code,
                message,
            ),
        )

    def list_provisioning_history(self, device_id):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, device_id, port_id, step, status, request_json, "
                "response_json, error_code, message, created_at "
                "FROM device_provisioning_history WHERE device_id = %s "
                "ORDER BY created_at, id",
                (device_id,),
            )
            rows = cursor.fetchall()
            for row in rows:
                row["request"] = self._json_value(row.pop("request_json"), None)
                row["response"] = self._json_value(row.pop("response_json"), None)
            return rows

    def list_sensor_readings(self):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT metric, value, unit, recorded_at FROM sensor_readings "
                "ORDER BY recorded_at DESC LIMIT 100"
            )
            return cursor.fetchall()

    def list_automations(self):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT automation_id, name, trigger_text AS `trigger`, "
                "condition_text AS `condition`, action_text AS `action`, "
                "enabled, last_result FROM automation_rules ORDER BY automation_id"
            )
            return cursor.fetchall()

    def update_automation(self, automation_id, enabled):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE automation_rules SET enabled = %s WHERE automation_id = %s",
                (enabled, automation_id),
            )
            connection.commit()
        return next(
            (item for item in self.list_automations() if item["automation_id"] == automation_id),
            None,
        )

    def list_history(self):
        return self.list_control_history()

    def get_settings(self):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute("SELECT setting_key, setting_value FROM settings")
            return {key: value for key, value in cursor.fetchall()}

    def update_settings(self, updates):
        allowed = {"system_mode", "temperature_threshold", "language"}
        with self.connection() as connection:
            cursor = connection.cursor()
            for key, value in updates.items():
                if key in allowed:
                    cursor.execute(
                        "UPDATE settings SET setting_value = %s WHERE setting_key = %s",
                        (str(value), key),
                    )
            connection.commit()
        return self.get_settings()
