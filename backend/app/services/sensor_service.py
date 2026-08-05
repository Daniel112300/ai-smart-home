from datetime import datetime, timezone
import hashlib
import json

from app.clients.esp32_hardware_client import HardwareClientError
from app.sensor_config import CORE_SENSOR_KEYS, SENSOR_DEFINITIONS, SENSOR_QUALITIES


class SensorService:
    def __init__(self, repository, hardware_client, config):
        self.repository = repository
        self.hardware_client = hardware_client
        self.controller = {
            "controller_id": config["SENSOR_CONTROLLER_ID"],
            "host": config["SENSOR_CONTROLLER_HOST"],
            "port": config["SENSOR_CONTROLLER_PORT"],
            "health_path": config["SENSOR_CONTROLLER_HEALTH_PATH"],
            "status_path": config["SENSOR_CONTROLLER_STATUS_PATH"],
            "readings_path": config["SENSOR_CONTROLLER_READINGS_PATH"],
            "timeout_seconds": config["SENSOR_REQUEST_TIMEOUT_SECONDS"],
        }
        self.stale_after_seconds = config["SENSOR_STALE_AFTER_SECONDS"]
        self.offline_after_seconds = config["SENSOR_OFFLINE_AFTER_SECONDS"]
        self.hardware_mode = config["SENSOR_HARDWARE_MODE"]

    def readings(self):
        return self.repository.list_sensor_readings()

    def latest(self):
        environment = self.get_latest_environment_state()
        return {
            key: value for key, value in environment.items()
            if key in CORE_SENSOR_KEYS
        }

    def refresh_environment(self):
        """Poll real hardware on demand and always return a safe environment view."""
        poll_error = None
        if self.hardware_client.mode == "esp32":
            _result, poll_error = self.fetch_from_controller()
        environment = self.get_latest_environment_state(allow_mock_fetch=True)
        if poll_error:
            environment["refresh_error"] = poll_error
        return environment

    def ingest_readings(self, payload, source="esp32_push", idempotency_key=None):
        error = self._validate_payload(payload)
        if error:
            return None, error
        measured_at = self._parse_timestamp(payload["timestamp"])
        if not measured_at:
            return None, self._error(
                "INVALID_SENSOR_PAYLOAD",
                "Sensor timestamp 必須是含時區的 ISO 8601。",
            )

        normalized = []
        seen = set()
        for reading in payload["readings"]:
            sensor_key = reading.get("sensor_key")
            if not sensor_key or sensor_key in seen:
                return None, self._error(
                    "INVALID_SENSOR_PAYLOAD",
                    "Sensor Key 缺失或重複。",
                )
            seen.add(sensor_key)
            device = self.repository.get_registry_device(sensor_key)
            if not device:
                self.repository.add_system_event(
                    "unknown_sensor",
                    "warning",
                    f"拒絕未知 Sensor：{sensor_key}。",
                )
                return None, self._error("UNKNOWN_SENSOR", "Sensor 尚未註冊。")
            if device["provisioning_status"] != "active" or not device["enabled"]:
                return None, self._error(
                    "SENSOR_NOT_ACTIVE",
                    "Sensor Device 不是 Active 狀態。",
                )
            item, reading_error = self.normalize_reading(
                reading,
                payload["controller_id"],
                measured_at,
                source,
                device,
                idempotency_key,
            )
            if reading_error and reading_error["code"] != "SENSOR_VALUE_OUT_OF_RANGE":
                return None, reading_error
            normalized.append(item)
            if reading_error:
                self.repository.add_system_event(
                    "invalid_sensor_value",
                    "warning",
                    f"{sensor_key}：{reading_error['message']}",
                )

        persisted = self.repository.persist_sensor_readings(normalized)
        if not persisted["inserted"] and persisted["duplicates"]:
            return None, self._error(
                "DUPLICATE_READING",
                "相同 Sensor payload 已處理。",
            )
        now = self._utc_now()
        self.repository.update_controller_status({
            "controller_id": payload["controller_id"],
            "status": "mock" if source == "mock" else "online",
            "response_time_ms": payload.get("_response_time_ms"),
            "last_seen_at": now,
            "last_checked_at": now,
            "last_error_code": None,
            "metadata": {"source": source},
        })
        return {
            "accepted": len(persisted["inserted"]),
            "duplicates": persisted["duplicates"],
            "readings": persisted["inserted"],
            "source": source,
        }, None

    def fetch_from_controller(self):
        try:
            status_payload = self.hardware_client.get_status(self.controller)
            status_error = self._validate_controller_status(status_payload)
            if status_error:
                raise HardwareClientError(
                    status_error["code"], status_error["message"], "online"
                )
            readings_payload = self.hardware_client.get_sensor_readings(self.controller)
            response_time = readings_payload.pop("_response_time_ms", None)
            now = self._utc_now()
            self.repository.update_controller_status({
                "controller_id": self.controller["controller_id"],
                "status": "mock" if self.hardware_client.mode == "mock" else "online",
                "firmware_version": status_payload.get("firmware_version"),
                "uptime_seconds": status_payload.get("uptime_seconds"),
                "wifi_rssi": status_payload.get("wifi_rssi"),
                "free_heap": status_payload.get("free_heap"),
                "response_time_ms": response_time,
                "last_seen_at": now,
                "last_checked_at": now,
                "last_error_code": None,
                "metadata": {"hardware_mode": self.hardware_client.mode},
            })
            return self.ingest_readings(
                readings_payload,
                source="mock" if self.hardware_client.mode == "mock" else "esp32_poll",
            )
        except HardwareClientError as error:
            self._record_controller_failure(error)
            return None, self._error(error.code, error.message)

    def get_latest_reading(self, sensor_key):
        reading = self.repository.get_latest_sensor_reading(sensor_key, valid_only=False)
        return self._with_health(reading) if reading else None

    def get_latest_environment_state(self, allow_mock_fetch=True):
        latest = {
            metric: self.repository.get_latest_sensor_reading(sensor_key, valid_only=False)
            for metric, sensor_key in CORE_SENSOR_KEYS.items()
        }
        if (
            allow_mock_fetch
            and self.hardware_client.mode == "mock"
            and not any(latest.values())
            and not any(
                self.repository.get_latest_sensor_reading(sensor_key, valid_only=False)
                for sensor_key in CORE_SENSOR_KEYS.values()
            )
        ):
            self.fetch_from_controller()
            return self.get_latest_environment_state(allow_mock_fetch=False)
        result = {
            metric: self._environment_item(reading)
            for metric, reading in latest.items()
        }
        statuses = [item["status"] for item in result.values() if item]
        controller = self.repository.get_controller_status(
            self.controller["controller_id"]
        )
        if controller and controller["status"] == "offline":
            environment_status = "offline"
        elif not statuses:
            environment_status = "unknown"
        elif all(status == "online" for status in statuses) and len(statuses) == 3:
            environment_status = "online"
        elif any(status == "offline" for status in statuses):
            environment_status = "offline"
        else:
            environment_status = "degraded"
        return {
            **result,
            "environment_status": environment_status,
            "source": (
                "Mock Sensor Data"
                if self.hardware_client.mode == "mock"
                else "ESP32 Sensor Data"
            ),
            "last_updated": max(
                (
                    item["measured_at"] for item in result.values()
                    if item and item.get("measured_at")
                ),
                default=None,
            ),
            "gateway": self._gateway_view(controller),
        }

    def get_sensor_history(self, sensor_key=None, filters=None):
        query = dict(filters or {})
        if sensor_key:
            query["sensor_key"] = sensor_key
        for field in ("start", "end"):
            if query.get(field):
                query[field] = self._parse_timestamp(query[field])
        return self.repository.list_sensor_telemetry(query)

    def get_sensor_health(self):
        now = datetime.now(timezone.utc)
        result = []
        for status in self.repository.list_sensor_statuses():
            effective = self._effective_status(status, now)
            result.append({**status, "status": effective})
        return result

    def find_stale_sensors(self):
        return [
            status for status in self.get_sensor_health()
            if status["status"] in {"stale", "offline"}
        ]

    def get_controller_status(self, controller_id=None):
        return self.repository.get_controller_status(
            controller_id or self.controller["controller_id"]
        )

    def get_automation_context(self):
        environment = self.get_latest_environment_state()
        context = {
            "temperature": None,
            "humidity": None,
            "presence": None,
            "timestamp": environment.get("last_updated"),
            "quality": {},
            "source": environment["source"],
            "sensor_health": self.get_sensor_health(),
        }
        for metric in ("temperature", "humidity", "presence"):
            item = environment.get(metric)
            if item and item["status"] == "online" and item["quality"] in {"good", "degraded"}:
                context[metric] = item["value"]
                context["quality"][metric] = item["quality"]
        return context

    def normalize_reading(
        self, reading, controller_id, measured_at, source, device,
        batch_idempotency_key=None,
    ):
        error = self.validate_reading(reading, device)
        definition = SENSOR_DEFINITIONS.get(reading.get("capability"))
        if not definition:
            return None, error
        value = reading.get("value")
        quality = reading.get("quality", "unknown")
        value_numeric = None
        value_boolean = None
        value_text = None
        if definition["value_type"] == "numeric" and isinstance(value, (int, float)):
            value_numeric = float(value)
        elif definition["value_type"] == "boolean" and isinstance(value, bool):
            value_boolean = value
        else:
            value_text = str(value) if value is not None else None
        if error and error["code"] == "SENSOR_VALUE_OUT_OF_RANGE":
            quality = "invalid"
        reading_key = batch_idempotency_key or self._reading_hash(
            controller_id, reading["sensor_key"], measured_at, reading
        )
        return {
            "device_id": device["device_id"],
            "sensor_key": reading["sensor_key"],
            "capability_key": reading["capability"],
            "metric": definition["metric"],
            "value_numeric": value_numeric,
            "value_boolean": value_boolean,
            "value_text": value_text,
            "unit": definition["unit"],
            "quality": quality,
            "controller_id": controller_id,
            "source": source,
            "measured_at": measured_at,
            "received_at": self._utc_now(),
            "raw_payload": reading,
            "idempotency_key": f"{reading_key}:{reading['sensor_key']}",
            "error_code": error["code"] if error else None,
            "error_message": error["message"] if error else None,
        }, error

    def validate_reading(self, reading, device):
        capability = reading.get("capability")
        definition = SENSOR_DEFINITIONS.get(capability)
        if not definition or capability not in device["capabilities"]:
            return self._error(
                "INVALID_SENSOR_PAYLOAD",
                "Sensor Capability 未註冊或不支援。",
            )
        if reading.get("unit") != definition["unit"]:
            return self._error(
                "INVALID_SENSOR_PAYLOAD",
                "Sensor Unit 不符合內部標準。",
            )
        if reading.get("quality", "unknown") not in SENSOR_QUALITIES:
            return self._error("INVALID_SENSOR_PAYLOAD", "Sensor Quality 無效。")
        value = reading.get("value")
        if definition["value_type"] == "boolean":
            if not isinstance(value, bool):
                return self._error(
                    "INVALID_SENSOR_PAYLOAD",
                    "Presence value 必須是 boolean。",
                )
            return None
        if reading.get("quality") == "invalid" and value is None:
            return self._error(
                "SENSOR_VALUE_OUT_OF_RANGE",
                "Sensor value is unavailable.",
            )
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return self._error(
                "INVALID_SENSOR_PAYLOAD",
                "Sensor value 必須是數值。",
            )
        if not definition["minimum"] <= float(value) <= definition["maximum"]:
            return self._error(
                "SENSOR_VALUE_OUT_OF_RANGE",
                "Sensor value 超出允許範圍。",
            )
        return None

    def _validate_payload(self, payload):
        if not isinstance(payload, dict):
            return self._error("INVALID_SENSOR_PAYLOAD", "Payload 必須是 JSON Object。")
        if payload.get("controller_id") != self.controller["controller_id"]:
            return self._error(
                "INVALID_SENSOR_PAYLOAD",
                "Controller ID 不符合設定。",
            )
        if not isinstance(payload.get("readings"), list) or not payload["readings"]:
            return self._error(
                "INVALID_SENSOR_PAYLOAD",
                "Readings 必須是非空陣列。",
            )
        if not payload.get("timestamp"):
            return self._error("INVALID_SENSOR_PAYLOAD", "缺少 Sensor timestamp。")
        return None

    @staticmethod
    def _validate_controller_status(payload):
        required = {
            "controller_id",
            "firmware_version",
            "uptime_seconds",
            "wifi_rssi",
            "free_heap",
            "timestamp",
        }
        if not isinstance(payload, dict) or not required.issubset(payload):
            return {
                "code": "INVALID_SENSOR_PAYLOAD",
                "message": "Controller status payload 欄位不完整。",
            }
        return None

    def _record_controller_failure(self, error):
        now = self._utc_now()
        self.repository.update_controller_status({
            "controller_id": self.controller["controller_id"],
            "status": "offline",
            "response_time_ms": error.response_time_ms,
            "last_seen_at": None,
            "last_checked_at": now,
            "last_error_code": error.code,
            "metadata": {"hardware_mode": self.hardware_client.mode},
        })
        for sensor_key in CORE_SENSOR_KEYS.values():
            self.repository.update_sensor_failure(
                sensor_key, error.code, error.message, "offline"
            )

    def _environment_item(self, reading):
        if not reading:
            return None
        health = self._with_health(reading)
        value = (
            reading["value_numeric"]
            if reading.get("value_numeric") is not None
            else reading.get("value_boolean")
            if reading.get("value_boolean") is not None
            else reading.get("value_text")
        )
        return {
            "sensor_key": reading["sensor_key"],
            "value": value,
            "unit": reading["unit"],
            "quality": reading["quality"],
            "status": health["status"],
            "source": reading["source"],
            "measured_at": reading["measured_at"],
            "received_at": reading["received_at"],
            "controller_id": reading["controller_id"],
            "measured_at_ms": reading.get("raw_payload", {}).get("measured_at_ms"),
            "sensor_valid": reading.get("raw_payload", {}).get("sensor_valid"),
        }

    @staticmethod
    def _gateway_view(controller):
        if not controller:
            return None
        return {
            "status": controller.get("status", "unknown"),
            "last_seen_at": controller.get("last_seen_at"),
            "last_checked_at": controller.get("last_checked_at"),
            "response_time_ms": controller.get("response_time_ms"),
            "error_code": controller.get("last_error_code"),
        }

    def _with_health(self, reading):
        age = (
            datetime.now(timezone.utc) - self._as_datetime(reading["measured_at"])
        ).total_seconds()
        if reading["quality"] == "invalid":
            status = "invalid"
        elif age > self.offline_after_seconds:
            status = "offline"
        elif age > self.stale_after_seconds:
            status = "stale"
        else:
            status = "online"
        return {**reading, "status": status}

    def _effective_status(self, status, now):
        if status["status"] == "invalid":
            return "invalid"
        seen = status.get("last_seen_at")
        if not seen:
            return status.get("status", "unknown")
        age = (now - self._as_datetime(seen)).total_seconds()
        if age > self.offline_after_seconds:
            return "offline"
        if age > self.stale_after_seconds:
            return "stale"
        return "online"

    @staticmethod
    def _parse_timestamp(value):
        try:
            timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return timestamp.astimezone(timezone.utc) if timestamp.tzinfo else None
        except (AttributeError, TypeError, ValueError):
            return None

    @staticmethod
    def _as_datetime(value):
        if isinstance(value, datetime):
            timestamp = value
        else:
            timestamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return timestamp.replace(tzinfo=timezone.utc) if timestamp.tzinfo is None else timestamp.astimezone(timezone.utc)

    @staticmethod
    def _reading_hash(controller_id, sensor_key, measured_at, reading):
        raw = json.dumps(
            [controller_id, sensor_key, measured_at.isoformat(), reading],
            ensure_ascii=False,
            sort_keys=True,
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def _utc_now():
        return datetime.now(timezone.utc)

    @staticmethod
    def _error(code, message):
        return {"code": code, "message": message}
