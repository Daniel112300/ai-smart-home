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
                "SELECT device_id, name, device_type, location, "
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
            return devices

    def _capabilities(self, connection, device_id):
        cursor = connection.cursor()
        cursor.execute(
            "SELECT capability_key FROM device_capabilities WHERE device_id = %s",
            (device_id,),
        )
        return [row[0] for row in cursor.fetchall()]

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
