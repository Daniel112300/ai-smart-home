import json

from app.ai_exceptions import (
    AIProviderError,
    AIProviderUnavailableError,
    ToolValidationError,
)


class AIAgentService:
    SYSTEM_INSTRUCTIONS = """
你是 AI Smart Home 的 AI Agent。只根據提供的 Decision Context 回答。
不得捏造設備、狀態或感測值；資料缺失或 stale 時必須說明資訊不足，且不得採取動作。
只可使用工具清單中的工具，不得產生 URL、GPIO、SQL、Python、Shell、ESP32 IP 或 IR raw code。
control_device 與 create_automation 只可建立待確認 Action，不得自行執行。
說明建議、限制與不確定性；不可輸出內部推理過程或 chain-of-thought。
""".strip()

    def __init__(
        self, provider, mock_provider, fallback_to_mock, conversations,
        context_builder, sanitizer, tool_registry, validator, confirmations,
        max_tool_calls=5,
    ):
        self.provider = provider
        self.mock_provider = mock_provider
        self.fallback_to_mock = fallback_to_mock
        self.conversations = conversations
        self.context_builder = context_builder
        self.sanitizer = sanitizer
        self.tool_registry = tool_registry
        self.validator = validator
        self.confirmations = confirmations
        self.max_tool_calls = max_tool_calls

    def chat(self, message, session_id=None):
        session = self.conversations.get_or_create(session_id)
        self.conversations.add_message(session["session_id"], "user", message)
        context = self.sanitizer.sanitize(self.context_builder.build())
        prompt = (
            f"使用者訊息：{message}\n"
            f"Decision Context：{json.dumps(context, ensure_ascii=False, default=str)}"
        )
        provider, provider_name = self._active_provider()
        result, used_fallback = self._generate(provider, prompt, context)
        if used_fallback:
            provider = self.mock_provider
            provider_name = "mock_fallback"
        result["provider"] = provider_name
        tool_calls = []
        pending_actions = []
        seen = set()
        response = result
        for _ in range(self.max_tool_calls):
            calls = response.get("tool_calls", [])
            if not calls:
                break
            outputs = []
            for call in calls:
                signature = (call["name"], json.dumps(call["arguments"], sort_keys=True))
                if signature in seen:
                    raise ToolValidationError("偵測到重複工具呼叫。")
                seen.add(signature)
                tool = self.tool_registry.get(call["name"])
                if not tool:
                    raise ToolValidationError("未知工具。")
                self.validator.validate(tool, call["arguments"])
                tool_calls.append(call)
                if tool["side_effect"]:
                    pending_actions.append(
                        self.confirmations.create(
                            session["session_id"], response["response_id"], call
                        )
                    )
                else:
                    output = self.tool_registry.execute_read_only(
                        call["name"], call["arguments"]
                    )
                    outputs.append({
                        "call_id": call["call_id"],
                        "output": self.sanitizer._clean(output),
                    })
            if pending_actions or not outputs:
                break
            response = provider.continue_tool_response(
                response["response_id"], outputs, self.SYSTEM_INSTRUCTIONS,
                self.tool_registry.openai_tools(),
            )
            result = response
        assistant_message = result.get("assistant_message") or (
            "此操作需要你的確認。" if pending_actions else "已完成處理。"
        )
        usage = result.get("usage") or {}
        self.conversations.add_message(
            session["session_id"], "assistant", assistant_message,
            provider=provider_name, model=result.get("model"),
            response_id=result.get("response_id"),
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
        )
        return {
            "assistant_message": assistant_message,
            "session_id": session["session_id"],
            "provider": provider_name,
            "response_id": result.get("response_id"),
            "decision_context_summary": self._summary(context),
            "tool_calls": tool_calls,
            "pending_actions": pending_actions,
        }

    def handle_input(self, payload):
        if payload.get("input_type") not in {"text", "voice", "autonomous"}:
            raise ValueError("不支援的 AI input_type。")
        content = str(payload.get("content") or "").strip()
        if not content:
            raise ValueError("AI content 不可為空。")
        return self.chat(content, payload.get("session_id"))

    def confirm(self, action_id):
        existing = self.confirmations.repository.get_pending_action(action_id)
        if existing and existing["status"] == "succeeded":
            return {"action": existing, "assistant_message": None}
        action = self.confirmations.confirm(action_id)
        if not action:
            return None
        if action["status"] != "succeeded":
            return {"action": action, "assistant_message": None}
        provider, provider_name = self._active_provider()
        response = provider.continue_tool_response(
            action["response_id"],
            [{"call_id": action["tool_call_id"], "output": action.get("result", {})}],
            self.SYSTEM_INSTRUCTIONS, self.tool_registry.openai_tools(),
        )
        message = response.get("assistant_message") or "Action 已執行完成。"
        self.conversations.add_message(
            action["session_id"], "tool",
            json.dumps(action.get("result", {}), ensure_ascii=False, default=str),
            tool_call_id=action["tool_call_id"], provider=provider_name,
        )
        self.conversations.add_message(
            action["session_id"], "assistant", message,
            provider=provider_name, response_id=response.get("response_id"),
            model=response.get("model"),
        )
        return {"action": action, "assistant_message": message}

    def _generate(self, provider, prompt, context):
        try:
            arguments = (
                self.SYSTEM_INSTRUCTIONS, prompt, self.tool_registry.openai_tools()
            )
            if provider is self.mock_provider:
                return provider.generate_response(*arguments, context=context), False
            return provider.generate_response(*arguments), False
        except AIProviderError:
            if not self.fallback_to_mock or provider is self.mock_provider:
                raise
            return self.mock_provider.generate_response(
                self.SYSTEM_INSTRUCTIONS, prompt,
                self.tool_registry.openai_tools(), context=context,
            ), True

    def _active_provider(self):
        if self.provider.name == "openai":
            return self.provider, "openai"
        return self.provider, self.provider.name

    @staticmethod
    def _summary(context):
        return {
            "built_at": context.get("built_at"),
            "environment": context.get("environment"),
            "presence": context.get("presence"),
            "comfort": context.get("comfort"),
            "budget": context.get("budget"),
            "current_recommendation": context.get("current_recommendation"),
        }


AIChatService = AIAgentService
