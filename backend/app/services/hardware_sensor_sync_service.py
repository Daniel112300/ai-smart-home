from datetime import datetime, timezone
from uuid import uuid4

from app.providers.hardware.base import HardwareProviderError


class HardwareSensorSyncService:
    def __init__(self, hardware, sensor_service, repository):
        self.hardware = hardware
        self.sensors = sensor_service
        self.repository = repository

    def sync(self):
        started = datetime.now(timezone.utc)
        try:
            payload = self.hardware.get_sensors()
            normalized = {
                "controller_id": self.sensors.controller["controller_id"],
                "timestamp": payload.get("timestamp") or started.isoformat(),
                "readings": [
                    self._reading("room_temperature", "temperature_sensor",
                                  payload.get("temperature"), "celsius"),
                    self._reading("room_humidity", "humidity_sensor",
                                  payload.get("humidity"), "percent"),
                    self._reading("room_presence", "presence_sensor",
                                  payload.get("presence"), "boolean"),
                ],
            }
            result, error = self.sensors.ingest_readings(
                normalized, source=f"hardware_{self.hardware.name}",
                idempotency_key=uuid4().hex,
            )
            self.repository.add_hardware_sync_log({
                "provider": self.hardware.name,
                "status": "failed" if error else "success",
                "error_code": error.get("code") if error else None,
                "duration_ms": self._duration(started),
            })
            return result, error
        except HardwareProviderError as error:
            self.repository.add_hardware_sync_log({
                "provider": self.hardware.name, "status": "failed",
                "error_code": error.code, "duration_ms": self._duration(started),
            })
            return None, {"code": error.code, "message": error.message}

    @staticmethod
    def _reading(sensor_key, capability, value, unit):
        return {
            "sensor_key": sensor_key, "capability": capability,
            "value": value, "unit": unit, "quality": "good",
        }

    @staticmethod
    def _duration(started):
        return round((datetime.now(timezone.utc) - started).total_seconds() * 1000, 2)
