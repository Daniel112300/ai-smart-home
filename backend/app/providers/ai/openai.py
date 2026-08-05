import json

from app.ai_exceptions import (
    AIInvalidResponseError,
    AIProviderError,
    AIProviderTimeoutError,
    AIProviderUnavailableError,
)
from app.providers.ai.base import BaseAiProvider


class OpenAiProvider(BaseAiProvider):
    name = "openai"

    def __init__(self, config, client=None):
        self.api_key = config.get("OPENAI_API_KEY", "")
        self.model = config.get("OPENAI_MODEL", "")
        self.store = bool(config.get("OPENAI_STORE_RESPONSES", False))
        self.max_output_tokens = config.get("OPENAI_MAX_OUTPUT_TOKENS")
        self._client = client
        self.timeout = float(config.get("OPENAI_TIMEOUT_SECONDS", 30))
        self._response_outputs = {}

    def _get_client(self):
        if not self.api_key or not self.model:
            raise AIProviderUnavailableError(
                "OpenAI Provider 需要 OPENAI_API_KEY 與 OPENAI_MODEL。"
            )
        if self._client is None:
            try:
                from openai import OpenAI
                self._client = OpenAI(
                    api_key=self.api_key,
                    timeout=self.timeout,
                    max_retries=2,
                )
            except (ImportError, ValueError) as error:
                raise AIProviderUnavailableError("OpenAI Provider 無法初始化。") from error
        return self._client

    def generate_response(self, instructions, user_input, tools, context=None):
        payload = {
            "model": self.model,
            "instructions": instructions,
            "input": user_input,
            "tools": tools,
            "parallel_tool_calls": False,
            "store": self.store,
        }
        if self.max_output_tokens:
            payload["max_output_tokens"] = self.max_output_tokens
        return self._request(payload)

    def continue_tool_response(self, response_id, tool_outputs, instructions, tools):
        function_outputs = [
            {
                "type": "function_call_output",
                "call_id": item["call_id"],
                "output": json.dumps(
                    item["output"], ensure_ascii=False, default=str
                ),
            }
            for item in tool_outputs
        ]
        payload = {
            "model": self.model,
            "instructions": instructions,
            "input": function_outputs,
            "tools": tools,
            "parallel_tool_calls": False,
            "store": self.store,
        }
        if self.store:
            payload["previous_response_id"] = response_id
        else:
            payload["input"] = self._response_outputs.get(response_id, []) + function_outputs
        return self._request(payload)

    def health_check(self):
        try:
            self._get_client()
            return {"available": True, "provider": self.name}
        except AIProviderUnavailableError as error:
            return {"available": False, "provider": self.name, "reason": str(error)}

    def _request(self, payload):
        try:
            response = self._get_client().responses.create(**payload)
        except AIProviderUnavailableError:
            raise
        except Exception as error:
            error_name = type(error).__name__
            if error_name in {"APITimeoutError", "TimeoutException"}:
                raise AIProviderTimeoutError("OpenAI 回應逾時。") from error
            if error_name in {
                "AuthenticationError", "PermissionDeniedError",
                "APIConnectionError", "RateLimitError",
            }:
                raise AIProviderUnavailableError("OpenAI Provider 暫時無法使用。") from error
            raise AIProviderError("OpenAI 請求失敗。") from error
        response_id = getattr(response, "id", None)
        self._response_outputs[response_id] = [
            item.model_dump(exclude_none=True)
            if hasattr(item, "model_dump")
            else {
                key: value for key, value in vars(item).items()
                if value is not None
            }
            for item in (getattr(response, "output", []) or [])
        ]
        return self._normalize(response)

    @staticmethod
    def _normalize(response):
        tool_calls = []
        for item in getattr(response, "output", []) or []:
            if getattr(item, "type", None) == "function_call":
                try:
                    arguments = json.loads(getattr(item, "arguments", "{}"))
                except (TypeError, json.JSONDecodeError) as error:
                    raise AIInvalidResponseError("OpenAI 工具參數不是有效 JSON。") from error
                tool_calls.append({
                    "call_id": item.call_id,
                    "name": item.name,
                    "arguments": arguments,
                })
        usage = getattr(response, "usage", None)
        if hasattr(usage, "model_dump"):
            usage = usage.model_dump()
        return {
            "response_id": getattr(response, "id", None),
            "assistant_message": getattr(response, "output_text", "") or "",
            "tool_calls": tool_calls,
            "usage": usage or {},
            "model": getattr(response, "model", None),
        }
