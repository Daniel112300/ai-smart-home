from datetime import time


class ConditionEvaluationError(ValueError):
    pass


class ConditionEvaluator:
    OPERATORS = {
        "equals",
        "not_equals",
        "greater_than",
        "greater_than_or_equal",
        "less_than",
        "less_than_or_equal",
        "between",
        "in",
        "is_true",
        "is_false",
    }

    def evaluate(self, condition, context):
        self.validate(condition)
        actual = self._resolve_value(condition, context)
        expected = condition.get("value")
        operator = condition["operator"]
        if operator == "equals":
            return actual == expected
        if operator == "not_equals":
            return actual != expected
        if operator == "greater_than":
            return actual > expected
        if operator == "greater_than_or_equal":
            return actual >= expected
        if operator == "less_than":
            return actual < expected
        if operator == "less_than_or_equal":
            return actual <= expected
        if operator == "between":
            return self._between(actual, expected)
        if operator == "in":
            return actual in expected
        if operator == "is_true":
            return actual is True
        return actual is False

    def validate(self, condition):
        if not isinstance(condition, dict):
            raise ConditionEvaluationError("Condition 必須是 JSON object。")
        if condition.get("source") not in {"environment", "time", "device"}:
            raise ConditionEvaluationError("Condition source 不支援。")
        if condition.get("operator") not in self.OPERATORS:
            raise ConditionEvaluationError("Condition operator 不支援。")
        if not condition.get("field"):
            raise ConditionEvaluationError("Condition field 不可為空。")
        if condition["source"] == "device" and not condition.get("device_key"):
            raise ConditionEvaluationError("Device condition 必須包含 device_key。")
        if condition["operator"] == "between":
            value = condition.get("value")
            if not isinstance(value, dict) or not {"start", "end"} <= value.keys():
                raise ConditionEvaluationError("between 必須包含 start 與 end。")
        if condition["operator"] == "in" and not isinstance(condition.get("value"), list):
            raise ConditionEvaluationError("in 的 value 必須是陣列。")

    @staticmethod
    def _resolve_value(condition, context):
        source = condition["source"]
        if source == "environment":
            environment = context.get("environment", context)
            item = environment.get(condition["field"])
            return item.get("value") if isinstance(item, dict) else item
        if source == "time":
            return context.get("time", {}).get(condition["field"])
        device = context.get("devices", {}).get(condition["device_key"], {})
        field = condition["field"]
        if field == "current_state":
            return device.get("current_state", device.get("status"))
        return device.get(field)

    @classmethod
    def _between(cls, actual, bounds):
        if isinstance(actual, time) or (
            isinstance(actual, str) and ":" in actual
        ):
            actual_value = cls._minutes(actual)
            start = cls._minutes(bounds["start"])
            end = cls._minutes(bounds["end"])
            if start <= end:
                return start <= actual_value <= end
            return actual_value >= start or actual_value <= end
        return bounds["start"] <= actual <= bounds["end"]

    @staticmethod
    def _minutes(value):
        if isinstance(value, time):
            return value.hour * 60 + value.minute
        hour, minute = str(value).split(":")[:2]
        return int(hour) * 60 + int(minute)
