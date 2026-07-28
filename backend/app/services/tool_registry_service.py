class ToolRegistryService:
    def __init__(self, context_builder, devices, automations):
        self.context_builder = context_builder
        self.devices = devices
        self.automations = automations
        object_schema = {"type": "object", "properties": {}, "additionalProperties": False}
        self.tools = {
            "get_current_context": {"side_effect": False, "schema": object_schema},
            "get_environment": {"side_effect": False, "schema": object_schema},
            "get_energy_budget": {"side_effect": False, "schema": object_schema},
            "get_device_status": {
                "side_effect": False,
                "schema": {
                    "type": "object",
                    "properties": {"device_id": {"type": "string"}},
                    "required": ["device_id"],
                    "additionalProperties": False,
                },
            },
            "control_device": {
                "side_effect": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "device_id": {"type": "string"},
                        "action": {"type": "string", "enum": ["turn_on", "turn_off"]},
                        "parameters": {"type": "object"},
                    },
                    "required": ["device_id", "action"],
                    "additionalProperties": False,
                },
            },
            "create_automation": {
                "side_effect": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "trigger_type": {"type": "string"},
                        "conditions_json": {"type": "array"},
                        "actions_json": {"type": "array"},
                    },
                    "required": ["name", "trigger_type", "conditions_json", "actions_json"],
                    "additionalProperties": False,
                },
            },
        }

    def openai_tools(self):
        return [
            {
                "type": "function",
                "name": name,
                "description": self._description(name),
                "parameters": definition["schema"],
                "strict": True,
            }
            for name, definition in self.tools.items()
        ]

    def get(self, name):
        return self.tools.get(name)

    def execute_read_only(self, name, arguments):
        if name == "get_current_context":
            return self.context_builder.build()
        if name == "get_environment":
            return self.context_builder.build()["environment"]
        if name == "get_energy_budget":
            return self.context_builder.build()["budget"]
        if name == "get_device_status":
            return self.devices.get_device(arguments["device_id"])
        raise KeyError(name)

    def execute_side_effect(self, name, arguments):
        if name == "control_device":
            result, error = self.devices.execute_action(
                arguments["device_id"], arguments["action"], "ai_chat",
                arguments.get("parameters"),
            )
        elif name == "create_automation":
            result, error = self.automations.create_rule(arguments)
        else:
            raise KeyError(name)
        return {"result": result, "error": error}

    @staticmethod
    def _description(name):
        return {
            "get_current_context": "取得目前已清理的智慧家庭決策情境。",
            "get_environment": "取得室內環境摘要。",
            "get_energy_budget": "取得目前能源預算。",
            "get_device_status": "依 Device ID 取得設備狀態。",
            "control_device": "提出設備 turn_on 或 turn_off 控制要求；執行前需要使用者確認。",
            "create_automation": "提出建立 Automation 的要求；執行前需要使用者確認。",
        }[name]
