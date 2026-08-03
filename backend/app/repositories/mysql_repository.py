import json
from uuid import uuid4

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

    def get_latest_control_history(self, device_id, source=None):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            query = (
                "SELECT control_history_id, device_id, action, previous_state, "
                "new_state, source, result, error_code, message, created_at "
                "FROM control_history WHERE device_id = %s"
            )
            params = [device_id]
            if source:
                query += " AND source = %s"
                params.append(source)
            query += " ORDER BY created_at DESC, control_history_id DESC LIMIT 1"
            cursor.execute(query, params)
            return cursor.fetchone()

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
        return self.list_sensor_telemetry(limit=100)

    def persist_sensor_readings(self, readings):
        inserted = []
        duplicates = []
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            try:
                for reading in readings:
                    cursor.execute(
                        "SELECT sensor_reading_id FROM sensor_readings "
                        "WHERE idempotency_key = %s",
                        (reading["idempotency_key"],),
                    )
                    if cursor.fetchone():
                        duplicates.append(reading["sensor_key"])
                        continue
                    legacy_value = (
                        reading["value_numeric"]
                        if reading["value_numeric"] is not None
                        else 1 if reading["value_boolean"] else 0
                    )
                    cursor.execute(
                        "INSERT INTO sensor_readings "
                        "(device_id, sensor_key, capability_key, metric, value, "
                        "value_numeric, value_boolean, value_text, unit, quality, "
                        "controller_id, source, recorded_at, measured_at, received_at, "
                        "raw_payload_json, idempotency_key) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
                        "%s, %s, UTC_TIMESTAMP(6), %s, %s)",
                        (
                            reading["device_id"],
                            reading["sensor_key"],
                            reading["capability_key"],
                            reading["metric"],
                            legacy_value,
                            reading["value_numeric"],
                            reading["value_boolean"],
                            reading["value_text"],
                            reading["unit"],
                            reading["quality"],
                            reading["controller_id"],
                            reading["source"],
                            reading["measured_at"],
                            reading["measured_at"],
                            json.dumps(reading["raw_payload"], ensure_ascii=False),
                            reading["idempotency_key"],
                        ),
                    )
                    reading_id = cursor.lastrowid
                    cursor.execute(
                        "INSERT INTO sensor_status "
                        "(sensor_device_id, status, last_seen_at, last_valid_reading_at, "
                        "last_error_code, last_error_message, consecutive_failures, updated_at) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s, UTC_TIMESTAMP(6)) "
                        "ON DUPLICATE KEY UPDATE status = VALUES(status), "
                        "last_seen_at = VALUES(last_seen_at), "
                        "last_valid_reading_at = COALESCE(VALUES(last_valid_reading_at), "
                        "last_valid_reading_at), last_error_code = VALUES(last_error_code), "
                        "last_error_message = VALUES(last_error_message), "
                        "consecutive_failures = IF(VALUES(status) = 'invalid', "
                        "consecutive_failures + 1, 0), "
                        "updated_at = UTC_TIMESTAMP(6)",
                        (
                            reading["device_id"],
                            "online" if reading["quality"] != "invalid" else "invalid",
                            reading["measured_at"],
                            reading["measured_at"] if reading["quality"] != "invalid" else None,
                            reading.get("error_code"),
                            reading.get("error_message"),
                            0 if reading["quality"] != "invalid" else 1,
                        ),
                    )
                    inserted.append({**reading, "id": reading_id})
                connection.commit()
            except Exception:
                connection.rollback()
                raise
        return {"inserted": inserted, "duplicates": duplicates}

    def list_sensor_telemetry(self, filters=None, limit=500):
        filters = filters or {}
        clauses = ["sensor_key IS NOT NULL"]
        values = []
        mapping = {
            "sensor_key": "sensor_key",
            "capability": "capability_key",
            "quality": "quality",
            "source": "source",
            "controller_id": "controller_id",
        }
        for key, column in mapping.items():
            if filters.get(key):
                clauses.append(f"{column} = %s")
                values.append(filters[key])
        if filters.get("start"):
            clauses.append("measured_at >= %s")
            values.append(filters["start"])
        if filters.get("end"):
            clauses.append("measured_at <= %s")
            values.append(filters["end"])
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT sensor_reading_id AS id, device_id, sensor_key, capability_key, "
                "value_numeric, value_boolean, value_text, unit, quality, "
                "controller_id, source, measured_at, received_at, raw_payload_json, "
                "idempotency_key FROM sensor_readings WHERE "
                + " AND ".join(clauses)
                + " ORDER BY measured_at DESC, sensor_reading_id DESC LIMIT %s",
                (*values, limit),
            )
            rows = cursor.fetchall()
            for row in rows:
                row["raw_payload"] = self._json_value(
                    row.pop("raw_payload_json"), None
                )
            return rows

    def get_latest_sensor_reading(self, sensor_key, valid_only=True):
        filters = {"sensor_key": sensor_key}
        rows = self.list_sensor_telemetry(filters, limit=100)
        return next(
            (
                row for row in rows
                if not valid_only or row["quality"] in {"good", "degraded"}
            ),
            None,
        )

    def list_sensor_statuses(self):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT sensor_device_id, status, last_seen_at, "
                "last_valid_reading_at, last_error_code, last_error_message, "
                "consecutive_failures, updated_at FROM sensor_status "
                "ORDER BY sensor_device_id"
            )
            return cursor.fetchall()

    def update_sensor_failure(self, sensor_key, code, message, status="offline"):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE sensor_status SET status = %s, last_error_code = %s, "
                "last_error_message = %s, consecutive_failures = consecutive_failures + 1, "
                "updated_at = UTC_TIMESTAMP(6) WHERE sensor_device_id = %s",
                (status, code, message, sensor_key),
            )
            connection.commit()

    def update_controller_status(self, controller):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO controller_status "
                "(controller_id, status, firmware_version, uptime_seconds, wifi_rssi, "
                "free_heap, response_time_ms, last_seen_at, last_checked_at, "
                "last_error_code, metadata_json) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
                "ON DUPLICATE KEY UPDATE status = VALUES(status), "
                "firmware_version = COALESCE(VALUES(firmware_version), firmware_version), "
                "uptime_seconds = COALESCE(VALUES(uptime_seconds), uptime_seconds), "
                "wifi_rssi = COALESCE(VALUES(wifi_rssi), wifi_rssi), "
                "free_heap = COALESCE(VALUES(free_heap), free_heap), "
                "response_time_ms = VALUES(response_time_ms), "
                "last_seen_at = COALESCE(VALUES(last_seen_at), last_seen_at), "
                "last_checked_at = VALUES(last_checked_at), "
                "last_error_code = VALUES(last_error_code), "
                "metadata_json = VALUES(metadata_json)",
                (
                    controller["controller_id"],
                    controller["status"],
                    controller.get("firmware_version"),
                    controller.get("uptime_seconds"),
                    controller.get("wifi_rssi"),
                    controller.get("free_heap"),
                    controller.get("response_time_ms"),
                    controller.get("last_seen_at"),
                    controller.get("last_checked_at"),
                    controller.get("last_error_code"),
                    json.dumps(controller.get("metadata", {}), ensure_ascii=False),
                ),
            )
            connection.commit()
        return self.get_controller_status(controller["controller_id"])

    def get_controller_status(self, controller_id):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT controller_id, status, firmware_version, uptime_seconds, "
                "wifi_rssi, free_heap, response_time_ms, last_seen_at, "
                "last_checked_at, last_error_code, metadata_json "
                "FROM controller_status WHERE controller_id = %s",
                (controller_id,),
            )
            row = cursor.fetchone()
            if row:
                row["metadata"] = self._json_value(row.pop("metadata_json"), {})
            return row

    def add_system_event(self, event_type, severity, message):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO system_events "
                "(event_type, severity, message, created_at) "
                "VALUES (%s, %s, %s, UTC_TIMESTAMP(6))",
                (event_type, severity, message),
            )
            connection.commit()
        return {"event_type": event_type, "severity": severity, "message": message}

    def list_automation_rules(self, filters=None):
        filters = filters or {}
        clauses, params = [], []
        if "enabled" in filters:
            clauses.append("enabled = %s")
            params.append(filters["enabled"])
        if filters.get("trigger_type"):
            clauses.append("trigger_type = %s")
            params.append(filters["trigger_type"])
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT automation_id AS id, automation_id, rule_key, name, "
                "description, enabled, trigger_type, conditions_json, actions_json, "
                "condition_logic, cooldown_seconds, priority, timezone, start_time, "
                "end_time, days_of_week_json, last_evaluated_at, last_triggered_at, "
                "next_run_at, development_seed, created_at, updated_at "
                f"FROM automation_rules{where} ORDER BY priority, automation_id",
                params,
            )
            return [self._decode_automation_rule(item) for item in cursor.fetchall()]

    def get_automation_rule(self, rule_id):
        return next((
            item for item in self.list_automation_rules() if item["id"] == rule_id
        ), None)

    def create_automation_rule(self, rule):
        rule_key = rule.get("rule_key") or f"rule_{uuid4().hex[:12]}"
        fields = (
            "rule_key, name, description, enabled, trigger_text, condition_text, "
            "action_text, last_result, trigger_type, conditions_json, actions_json, "
            "condition_logic, cooldown_seconds, priority, timezone, start_time, "
            "end_time, days_of_week_json, next_run_at, development_seed"
        )
        values = (
            rule_key, rule["name"], rule["description"], rule["enabled"],
            rule["trigger_type"], json.dumps(rule["conditions_json"], ensure_ascii=False),
            json.dumps(rule["actions_json"], ensure_ascii=False), "尚未執行",
            rule["trigger_type"], json.dumps(rule["conditions_json"], ensure_ascii=False),
            json.dumps(rule["actions_json"], ensure_ascii=False), rule["condition_logic"],
            rule["cooldown_seconds"], rule["priority"], rule["timezone"],
            rule.get("start_time"), rule.get("end_time"),
            json.dumps(rule["days_of_week_json"]), rule.get("next_run_at"),
            rule["development_seed"],
        )
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                f"INSERT INTO automation_rules ({fields}) VALUES "
                f"({','.join(['%s'] * len(values))})",
                values,
            )
            rule_id = cursor.lastrowid
            connection.commit()
        return self.get_automation_rule(rule_id)

    def update_automation_rule(self, rule_id, rule):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE automation_rules SET rule_key=%s, name=%s, description=%s, "
                "enabled=%s, trigger_type=%s, conditions_json=%s, actions_json=%s, "
                "condition_logic=%s, cooldown_seconds=%s, priority=%s, timezone=%s, "
                "start_time=%s, end_time=%s, days_of_week_json=%s, next_run_at=%s, "
                "development_seed=%s, updated_at=UTC_TIMESTAMP(6) "
                "WHERE automation_id=%s",
                (
                    rule.get("rule_key") or f"rule_{rule_id}", rule["name"],
                    rule["description"], rule["enabled"], rule["trigger_type"],
                    json.dumps(rule["conditions_json"], ensure_ascii=False),
                    json.dumps(rule["actions_json"], ensure_ascii=False),
                    rule["condition_logic"], rule["cooldown_seconds"], rule["priority"],
                    rule["timezone"], rule.get("start_time"), rule.get("end_time"),
                    json.dumps(rule["days_of_week_json"]), rule.get("next_run_at"),
                    rule["development_seed"], rule_id,
                ),
            )
            connection.commit()
        return self.get_automation_rule(rule_id)

    def delete_automation_rule(self, rule_id):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "DELETE FROM automation_rules WHERE automation_id=%s "
                "AND NOT EXISTS (SELECT 1 FROM automation_executions WHERE rule_id=%s)",
                (rule_id, rule_id),
            )
            connection.commit()
            return cursor.rowcount > 0

    def set_automation_enabled(self, rule_id, enabled):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE automation_rules SET enabled=%s, updated_at=UTC_TIMESTAMP(6) "
                "WHERE automation_id=%s", (enabled, rule_id),
            )
            connection.commit()
        return self.get_automation_rule(rule_id)

    def touch_automation_evaluated(self, rule_id, timestamp):
        return self._touch_automation(rule_id, "last_evaluated_at", timestamp)

    def touch_automation_triggered(self, rule_id, timestamp):
        return self._touch_automation(rule_id, "last_triggered_at", timestamp)

    def _touch_automation(self, rule_id, field, timestamp):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                f"UPDATE automation_rules SET {field}=%s WHERE automation_id=%s",
                (timestamp, rule_id),
            )
            connection.commit()
        return self.get_automation_rule(rule_id)

    def create_automation_execution(self, execution):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO automation_executions "
                "(rule_id, trigger_type, trigger_source, status, condition_result, "
                "context_json, started_at, completed_at, error_code, message) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    execution["rule_id"], execution["trigger_type"],
                    execution["trigger_source"], execution["status"],
                    json.dumps(execution.get("condition_result"), default=str),
                    json.dumps(execution.get("context_json"), default=str, ensure_ascii=False),
                    execution["started_at"], execution.get("completed_at"),
                    execution.get("error_code"), execution["message"],
                ),
            )
            execution_id = cursor.lastrowid
            connection.commit()
        return self._get_automation_execution(execution_id)

    def complete_automation_execution(
        self, execution_id, status, completed_at, error_code, message
    ):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE automation_executions SET status=%s, completed_at=%s, "
                "error_code=%s, message=%s WHERE id=%s",
                (status, completed_at, error_code, message, execution_id),
            )
            connection.commit()
        return self._get_automation_execution(execution_id)

    def create_automation_execution_action(self, action):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO automation_execution_actions "
                "(execution_id, device_id, action, previous_state, requested_state, "
                "result, error_code, message, control_history_id) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    action["execution_id"], action.get("device_id"), action["action"],
                    action.get("previous_state"), action.get("requested_state"),
                    action["result"], action.get("error_code"), action["message"],
                    action.get("control_history_id"),
                ),
            )
            action_id = cursor.lastrowid
            connection.commit()
            return {**action, "id": action_id}

    def list_automation_executions(self, filters=None):
        filters = filters or {}
        clauses, params = [], []
        for field in ("rule_id", "status", "trigger_type", "error_code"):
            if filters.get(field) is not None:
                clauses.append(f"e.{field}=%s")
                params.append(filters[field])
        if filters.get("device_id"):
            clauses.append(
                "EXISTS (SELECT 1 FROM automation_execution_actions a "
                "WHERE a.execution_id=e.id AND a.device_id=%s)"
            )
            params.append(filters["device_id"])
        if filters.get("start"):
            clauses.append("e.started_at >= %s")
            params.append(filters["start"])
        if filters.get("end"):
            clauses.append("e.started_at <= %s")
            params.append(filters["end"])
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT e.*, r.name AS rule_name FROM automation_executions e "
                f"JOIN automation_rules r ON r.automation_id=e.rule_id{where} "
                "ORDER BY e.started_at DESC, e.id DESC LIMIT 500",
                params,
            )
            return [self._decode_execution(item) for item in cursor.fetchall()]

    def _get_automation_execution(self, execution_id):
        items = self.list_automation_executions()
        return next((item for item in items if item["id"] == execution_id), None)

    def count_running_automation_executions(self):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM automation_executions WHERE status='running'"
            )
            return cursor.fetchone()[0]

    def update_automation_engine_status(self, updates):
        current = self.get_automation_engine_status() or {}
        merged = {**current, **{key: value for key, value in updates.items() if value is not None}}
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE automation_engine_status SET scheduler_status=%s, "
                "last_evaluation_at=%s, last_successful_run_at=%s, "
                "last_failed_run_at=%s, last_error_code=%s WHERE singleton_id=1",
                (
                    merged.get("scheduler_status", "not_started"),
                    merged.get("last_evaluation_at"), merged.get("last_successful_run_at"),
                    merged.get("last_failed_run_at"), merged.get("last_error_code"),
                ),
            )
            connection.commit()
        return self.get_automation_engine_status()

    def get_automation_engine_status(self):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT scheduler_status, last_evaluation_at, last_successful_run_at, "
                "last_failed_run_at, last_error_code, updated_at "
                "FROM automation_engine_status WHERE singleton_id=1"
            )
            return cursor.fetchone()

    @staticmethod
    def _decode_automation_rule(item):
        for field in ("conditions_json", "actions_json", "days_of_week_json"):
            if isinstance(item.get(field), str):
                item[field] = json.loads(item[field])
        return item

    @staticmethod
    def _decode_execution(item):
        for field in ("condition_result", "context_json"):
            if isinstance(item.get(field), str):
                item[field] = json.loads(item[field])
        return item

    def list_automations(self):
        return self.list_automation_rules()

    def update_automation(self, automation_id, enabled):
        return self.set_automation_enabled(automation_id, enabled)

    def list_history(self):
        return self.list_control_history()

    def get_settings(self):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute("SELECT setting_key, setting_value FROM settings")
            return {
                key: value
                for key, value in cursor.fetchall()
                if not key.startswith("auth_")
            }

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

    def get_auth_password_hash(self):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT setting_value FROM settings WHERE setting_key = %s",
                ("auth_password_hash",),
            )
            row = cursor.fetchone()
            return row[0] if row else None

    def set_auth_password_hash(self, password_hash):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO settings (setting_key, setting_value) VALUES (%s, %s) "
                "ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)",
                ("auth_password_hash", password_hash),
            )
            connection.commit()

    def get_current_energy_budget(self):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT period, budget_kwh, used_kwh, "
                "(budget_kwh-used_kwh) AS remaining_kwh, "
                "(used_kwh/budget_kwh) AS usage_ratio, status, source, updated_at "
                "FROM energy_budget WHERE budget_date=UTC_DATE() "
                "ORDER BY updated_at DESC LIMIT 1"
            )
            return cursor.fetchone()

    def get_comfort_preferences(self):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT preferred_temperature, preferred_humidity, "
                "sleep_temperature, away_temperature, auto_control, auto_suggest "
                "FROM user_preferences WHERE profile_key='default' LIMIT 1"
            )
            item = cursor.fetchone()
        return {**item, "source": "mysql"} if item else None

    def update_comfort_preferences(self, updates):
        allowed = {
            "preferred_temperature", "preferred_humidity", "sleep_temperature",
            "away_temperature", "auto_control", "auto_suggest",
        }
        values = {key: value for key, value in updates.items() if key in allowed}
        if values:
            assignments = ", ".join(f"{key}=%s" for key in values)
            with self.connection() as connection:
                cursor = connection.cursor()
                cursor.execute(
                    f"UPDATE user_preferences SET {assignments} WHERE profile_key='default'",
                    tuple(values.values()),
                )
                connection.commit()
        return self.get_comfort_preferences()

    def get_energy_settings(self):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT monthly_budget,electricity_price_per_kwh,"
                "air_conditioner_power_w,fan_power_w,light_power_w,billing_start_day "
                "FROM energy_settings WHERE profile_key='default' LIMIT 1"
            )
            item = cursor.fetchone()
        return {**item, "source": "mysql"} if item else None

    def update_energy_settings(self, updates):
        allowed = {
            "monthly_budget", "electricity_price_per_kwh",
            "air_conditioner_power_w", "fan_power_w", "light_power_w",
            "billing_start_day",
        }
        values = {key: value for key, value in updates.items() if key in allowed}
        if values:
            assignments = ", ".join(f"{key}=%s" for key in values)
            with self.connection() as connection:
                cursor = connection.cursor()
                cursor.execute(
                    f"UPDATE energy_settings SET {assignments} WHERE profile_key='default'",
                    tuple(values.values()),
                )
                connection.commit()
        return self.get_energy_settings()

    def get_energy_usage_for_period(self, start_at, end_at):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT COALESCE(SUM(usage_kwh),0) AS usage_kwh "
                "FROM energy_usage WHERE measured_at >= %s AND measured_at < %s",
                (start_at, end_at),
            )
            item = cursor.fetchone()
        return {**item, "source": "mysql"}

    def get_calendar_token(self, provider):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT provider,access_token,refresh_token,token_expiry,"
                "scopes_json AS scopes,updated_at "
                "FROM calendar_tokens WHERE provider=%s", (provider,)
            )
            item = cursor.fetchone()
        if item and isinstance(item.get("scopes"), str):
            item["scopes"] = json.loads(item["scopes"])
        return item

    def save_calendar_token(self, token):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO calendar_tokens "
                "(provider,access_token,refresh_token,token_expiry,scopes_json) "
                "VALUES (%s,%s,%s,%s,%s) "
                "ON DUPLICATE KEY UPDATE access_token=VALUES(access_token),"
                "refresh_token=COALESCE(VALUES(refresh_token),refresh_token),"
                "token_expiry=VALUES(token_expiry),scopes_json=VALUES(scopes_json)",
                (
                    token["provider"], token.get("access_token"),
                    token.get("refresh_token"), token.get("token_expiry"),
                    json.dumps(token.get("scopes") or []),
                ),
            )
            connection.commit()
        return self.get_calendar_token(token["provider"])

    def cache_schedule(self, schedule):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO schedule_cache "
                "(provider, schedule_date, payload_json, fetched_at, expires_at) "
                "VALUES (%s,%s,%s,UTC_TIMESTAMP(6),"
                "DATE_ADD(UTC_TIMESTAMP(6), INTERVAL 1 HOUR))",
                (
                    schedule["provider"], schedule["date"],
                    json.dumps(schedule, default=str, ensure_ascii=False),
                ),
            )
            connection.commit()
        return schedule

    def cache_weather(self, weather):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO weather_cache "
                "(provider, payload_json, observed_at, fetched_at, expires_at) "
                "VALUES (%s,%s,%s,UTC_TIMESTAMP(6),"
                "DATE_ADD(UTC_TIMESTAMP(6), INTERVAL 30 MINUTE))",
                (
                    weather["provider"],
                    json.dumps(weather, default=str, ensure_ascii=False),
                    weather["observed_at"],
                ),
            )
            connection.commit()
        return weather

    def save_decision_context(self, context):
        json_value = lambda value: json.dumps(
            value, default=str, ensure_ascii=False
        )
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO decision_context "
                "(environment_json, weather_json, calendar_json, budget_json, "
                "comfort_json, devices_json, automation_json, memory_json, "
                "full_context_json) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    json_value(context["environment"]),
                    json_value(context["weather"]),
                    json_value(context["calendar"]),
                    json_value(context["budget"]),
                    json_value(context["comfort"]),
                    json_value(context["devices"]),
                    json_value(context["automation"]),
                    json_value(context["memory"]),
                    json_value(context),
                ),
            )
            context_id = cursor.lastrowid
            connection.commit()
        return {**context, "id": context_id}

    def save_decision_history(self, context, decision):
        json_value = lambda value: json.dumps(
            value, default=str, ensure_ascii=False
        )
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO decision_history "
                "(context_id, input_json, analysis_json, recommendation, confidence, "
                "explanation, suggested_tool_json, execution_json, source, created_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    context["id"], json_value(context), json_value(decision["analysis"]),
                    decision["recommendation"], decision["confidence"],
                    decision["explanation"], json_value(decision.get("suggested_tool")),
                    json_value(decision["execution"]), decision["source"],
                    decision["created_at"],
                ),
            )
            decision_id = cursor.lastrowid
            connection.commit()
        return {**decision, "id": decision_id, "input": context}

    def get_latest_decision(self):
        items = self.list_decision_history(1)
        return items[0] if items else None

    def list_decision_history(self, limit=100):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, context_id, input_json AS input, "
                "analysis_json AS analysis, recommendation, confidence, explanation, "
                "suggested_tool_json AS suggested_tool, execution_json AS execution, "
                "source, created_at FROM decision_history "
                "ORDER BY created_at DESC, id DESC LIMIT %s",
                (limit,),
            )
            items = cursor.fetchall()
        for item in items:
            for field in ("input", "analysis", "suggested_tool", "execution"):
                if isinstance(item.get(field), str):
                    item[field] = json.loads(item[field])
        return items

    def create_ai_session(self, title):
        from uuid import uuid4
        session_id = uuid4().hex
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO ai_chat_sessions (session_id,title,status) VALUES (%s,%s,'active')",
                (session_id, title),
            )
            connection.commit()
        return self.get_ai_session(session_id)

    def get_ai_session(self, session_id):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT session_id,title,status,created_at,updated_at "
                "FROM ai_chat_sessions WHERE session_id=%s", (session_id,)
            )
            return cursor.fetchone()

    def list_ai_sessions(self):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT session_id,title,status,created_at,updated_at "
                "FROM ai_chat_sessions ORDER BY updated_at DESC"
            )
            return cursor.fetchall()

    def add_ai_message(self, session_id, role, content, metadata=None):
        metadata = metadata or {}
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO ai_chat_messages "
                "(session_id,role,content,provider,model,response_id,tool_call_id,"
                "input_tokens,output_tokens,status) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    session_id, role, content, metadata.get("provider"),
                    metadata.get("model"), metadata.get("response_id"),
                    metadata.get("tool_call_id"), metadata.get("input_tokens"),
                    metadata.get("output_tokens"), metadata.get("status", "completed"),
                ),
            )
            message_id = cursor.lastrowid
            cursor.execute(
                "UPDATE ai_chat_sessions SET updated_at=UTC_TIMESTAMP(6) WHERE session_id=%s",
                (session_id,),
            )
            connection.commit()
        return {"id": message_id, "session_id": session_id, "role": role, "content": content}

    def list_ai_messages(self, session_id):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT id,session_id,role,content,provider,model,response_id,"
                "tool_call_id,input_tokens,output_tokens,status,created_at "
                "FROM ai_chat_messages WHERE session_id=%s ORDER BY id",
                (session_id,),
            )
            return cursor.fetchall()

    def create_pending_action(self, action):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO ai_pending_actions "
                "(action_id,session_id,message_id,response_id,tool_call_id,tool_name,"
                "arguments_json,status,expires_at,idempotency_key) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    action["action_id"], action["session_id"], action.get("message_id"),
                    action.get("response_id"), action["tool_call_id"], action["tool_name"],
                    json.dumps(action["arguments"], ensure_ascii=False),
                    action["status"], action["expires_at"], action["idempotency_key"],
                ),
            )
            connection.commit()
        return self.get_pending_action(action["action_id"])

    def get_pending_action(self, action_id):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM ai_pending_actions WHERE action_id=%s", (action_id,))
            item = cursor.fetchone()
        if item and isinstance(item.get("arguments_json"), str):
            item["arguments"] = json.loads(item.pop("arguments_json"))
        elif item:
            item["arguments"] = item.pop("arguments_json")
        if item and isinstance(item.get("result_json"), str):
            item["result"] = json.loads(item.pop("result_json"))
        return item

    def list_pending_actions(self, session_id=None):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            query = "SELECT action_id FROM ai_pending_actions WHERE status='pending'"
            params = ()
            if session_id:
                query += " AND session_id=%s"
                params = (session_id,)
            query += " ORDER BY created_at DESC"
            cursor.execute(query, params)
            ids = [row["action_id"] for row in cursor.fetchall()]
        return [self.get_pending_action(action_id) for action_id in ids]

    def update_pending_action(self, action_id, updates):
        allowed = {
            "status", "result", "error_code", "confirmed_at", "rejected_at",
            "executed_at",
        }
        values = {key: value for key, value in updates.items() if key in allowed}
        if "result" in values:
            values["result_json"] = json.dumps(
                values.pop("result"), ensure_ascii=False, default=str
            )
        if not values:
            return self.get_pending_action(action_id)
        assignments = ", ".join(f"{key}=%s" for key in values)
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                f"UPDATE ai_pending_actions SET {assignments},updated_at=UTC_TIMESTAMP(6) "
                "WHERE action_id=%s",
                (*values.values(), action_id),
            )
            connection.commit()
        return self.get_pending_action(action_id)

    def add_hardware_sync_log(self, entry):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO hardware_sync_logs "
                "(provider,status,error_code,duration_ms) VALUES (%s,%s,%s,%s)",
                (entry["provider"], entry["status"], entry.get("error_code"),
                 entry.get("duration_ms")),
            )
            connection.commit()
        return entry

    def add_voice_request(self, entry):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO voice_requests "
                "(request_id,source,transcript,status,provider,duration_ms) "
                "VALUES (%s,%s,%s,%s,%s,%s)",
                (entry["request_id"], entry["source"], entry.get("transcript"),
                 entry["status"], entry["provider"], entry.get("duration_ms")),
            )
            connection.commit()
        return entry

    def get_autonomous_settings(self):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT enabled,mode,check_interval_seconds,"
                "allowed_devices_json AS allowed_devices,"
                "allowed_actions_json AS allowed_actions,quiet_hours_start,"
                "quiet_hours_end,minimum_confidence,cooldown_minutes,"
                "daily_maximum_actions,notify_before_action "
                "FROM autonomous_settings WHERE profile_key='default'"
            )
            item = cursor.fetchone()
        for key in ("allowed_devices", "allowed_actions"):
            if item and isinstance(item.get(key), str):
                item[key] = json.loads(item[key])
        return item

    def update_autonomous_settings(self, updates):
        allowed = {
            "enabled", "mode", "check_interval_seconds", "allowed_devices",
            "allowed_actions", "quiet_hours_start", "quiet_hours_end",
            "minimum_confidence", "cooldown_minutes", "daily_maximum_actions",
            "notify_before_action",
        }
        values = {key: value for key, value in updates.items() if key in allowed}
        for key in ("allowed_devices", "allowed_actions"):
            if key in values:
                values[f"{key}_json"] = json.dumps(values.pop(key))
        if values:
            assignments = ", ".join(f"{key}=%s" for key in values)
            with self.connection() as connection:
                cursor = connection.cursor()
                cursor.execute(
                    f"UPDATE autonomous_settings SET {assignments} "
                    "WHERE profile_key='default'", tuple(values.values())
                )
                connection.commit()
        return self.get_autonomous_settings()

    def add_autonomous_event(self, event):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT IGNORE INTO autonomous_events "
                "(event_key,event_type,status,context_json,recommendation,confidence,"
                "action_json,blocked_reason,reasoning_summary) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    event["event_key"], event["event_type"], event["status"],
                    json.dumps(event["context"], default=str),
                    event.get("recommendation"), event.get("confidence"),
                    json.dumps(event.get("action"), default=str)
                    if event.get("action") else None,
                    event.get("blocked_reason"), event.get("reasoning_summary"),
                ),
            )
            inserted = cursor.rowcount
            connection.commit()
        return event if inserted else None

    def list_autonomous_events(self, limit=100):
        with self.connection() as connection:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT id,event_key,event_type,status,context_json AS context,"
                "recommendation,confidence,action_json AS action,blocked_reason,"
                "reasoning_summary,created_at FROM autonomous_events "
                "ORDER BY created_at DESC LIMIT %s", (limit,)
            )
            items = cursor.fetchall()
        for item in items:
            for key in ("context", "action"):
                if isinstance(item.get(key), str):
                    item[key] = json.loads(item[key])
        return items

    def count_autonomous_actions_today(self):
        with self.connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM autonomous_events "
                "WHERE status='executed' AND DATE(created_at)=UTC_DATE()"
            )
            return cursor.fetchone()[0]
