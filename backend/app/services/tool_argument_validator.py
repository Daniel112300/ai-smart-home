from app.ai_exceptions import ToolValidationError


class ToolArgumentValidator:
    FORBIDDEN_KEYS = {
        "url", "gpio", "sql", "python", "shell", "command", "esp32_ip",
        "ir_raw_code",
    }

    def validate(self, tool, arguments):
        if not isinstance(arguments, dict):
            raise ToolValidationError("工具參數必須是 JSON Object。")
        lowered = {str(key).lower() for key in arguments}
        if lowered & self.FORBIDDEN_KEYS:
            raise ToolValidationError("工具參數包含禁止欄位。")
        required = set(tool["schema"].get("required", []))
        if not required <= arguments.keys():
            raise ToolValidationError("工具缺少必要參數。")
        allowed = set(tool["schema"].get("properties", {}))
        if not arguments.keys() <= allowed:
            raise ToolValidationError("工具包含未定義參數。")
        for key, value in arguments.items():
            rule = tool["schema"]["properties"][key]
            expected = rule.get("type")
            valid = {
                "string": isinstance(value, str),
                "object": isinstance(value, dict),
                "array": isinstance(value, list),
            }.get(expected, True)
            if not valid or ("enum" in rule and value not in rule["enum"]):
                raise ToolValidationError(f"工具參數 {key} 格式不正確。")
        return arguments
