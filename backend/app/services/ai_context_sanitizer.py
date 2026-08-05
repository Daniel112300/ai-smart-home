from datetime import date, datetime
from decimal import Decimal


class AIContextSanitizer:
    ALLOWED_SECTIONS = {
        "environment", "weather", "calendar", "budget", "energy", "presence",
        "comfort", "devices", "automation", "memory", "current_recommendation",
        "built_at",
    }
    FORBIDDEN_KEYS = {
        "id", "api_key", "password", "secret", "token", "stack_trace",
        "controller_host", "controller_port", "gpio", "sql", "ir_raw_code",
    }

    def sanitize(self, context):
        cleaned = {
            key: self._clean(value)
            for key, value in context.items()
            if key in self.ALLOWED_SECTIONS
        }
        return {key: value for key, value in cleaned.items() if value is not None}

    def _clean(self, value):
        if value is None:
            return None
        if isinstance(value, (datetime, date)):
            return value.isoformat().replace("+00:00", "Z")
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, dict):
            result = {}
            for key, item in value.items():
                normalized = str(key).lower()
                if normalized in self.FORBIDDEN_KEYS or any(
                    secret in normalized for secret in ("password", "secret", "api_key")
                ):
                    continue
                cleaned = self._clean(item)
                if cleaned is not None:
                    result[key] = cleaned
            return result
        if isinstance(value, (list, tuple)):
            return [item for item in (self._clean(item) for item in value) if item is not None]
        return value
