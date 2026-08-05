import json
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app import create_app
from app.ai_exceptions import AIProviderError
from app.providers.ai.openai import OpenAiProvider


class FakeResponses:
    def __init__(self, responses=None, error=None):
        self.items = list(responses or [])
        self.error = error
        self.calls = []

    def create(self, **payload):
        self.calls.append(payload)
        if self.error:
            raise self.error
        return self.items.pop(0)


class FakeClient:
    def __init__(self, responses):
        self.responses = responses


def response(text="", calls=None, response_id="resp_1"):
    output = [
        SimpleNamespace(
            type="function_call", call_id=call["call_id"], name=call["name"],
            arguments=json.dumps(call["arguments"]),
        )
        for call in (calls or [])
    ]
    return SimpleNamespace(
        id=response_id, output_text=text, output=output, model="test-model",
        usage=SimpleNamespace(model_dump=lambda: {
            "input_tokens": 10, "output_tokens": 5,
        }),
    )


class OpenAiAgentTestCase(unittest.TestCase):
    def app_with(self, responses=None, **config):
        fake_responses = FakeResponses(responses)
        app = create_app({
            "TESTING": True,
            "USE_MOCK_REPOSITORY": True,
            "AI_PROVIDER": "openai",
            "OPENAI_API_KEY": "test-key",
            "OPENAI_MODEL": "test-model",
            "OPENAI_CLIENT": FakeClient(fake_responses),
            **config,
        })
        return app, fake_responses

    def test_normal_response_and_context_injection(self):
        app, fake = self.app_with([response("環境正常。")])
        result = app.test_client().post("/api/v1/ai/chat", json={"message": "現在如何？"})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.get_json()["data"]["provider"], "openai")
        prompt = fake.calls[0]["input"]
        self.assertIn("Decision Context", prompt)
        self.assertNotIn("test-key", prompt)

    def test_read_only_tool_continues_to_final_response(self):
        app, fake = self.app_with([
            response(calls=[{
                "call_id": "call_1", "name": "get_energy_budget", "arguments": {},
            }]),
            response("預算充足。", response_id="resp_2"),
        ])
        result = app.test_client().post("/api/v1/ai/chat", json={"message": "能源預算？"})
        self.assertEqual(result.get_json()["data"]["assistant_message"], "預算充足。")
        self.assertTrue(any(
            item["type"] == "function_call_output"
            for item in fake.calls[1]["input"]
        ))

    def test_side_effect_requires_confirmation_and_is_idempotent(self):
        app, fake = self.app_with([
            response(calls=[{
                "call_id": "call_control", "name": "control_device",
                "arguments": {"device_id": "living_room_light", "action": "turn_on"},
            }]),
            response("已開啟。", response_id="resp_2"),
            response("已開啟。", response_id="resp_3"),
        ])
        client = app.test_client()
        chat = client.post("/api/v1/ai/chat", json={"message": "開燈"}).get_json()["data"]
        action = chat["pending_actions"][0]
        self.assertEqual(action["status"], "pending")
        before = len(app.extensions["services"].repository.list_control_history())
        first = client.post(f"/api/v1/ai/actions/{action['action_id']}/confirm")
        after = len(app.extensions["services"].repository.list_control_history())
        second = client.post(f"/api/v1/ai/actions/{action['action_id']}/confirm")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(after, before + 1)
        self.assertEqual(
            len(app.extensions["services"].repository.list_control_history()), after
        )

    def test_reject_does_not_execute(self):
        app, _ = self.app_with([response(calls=[{
            "call_id": "call_2", "name": "control_device",
            "arguments": {"device_id": "bedroom_light", "action": "turn_on"},
        }])])
        client = app.test_client()
        action = client.post("/api/v1/ai/chat", json={"message": "開燈"}).get_json()[
            "data"
        ]["pending_actions"][0]
        result = client.post(f"/api/v1/ai/actions/{action['action_id']}/reject")
        self.assertEqual(result.get_json()["data"]["status"], "rejected")

    def test_expired_action(self):
        app, _ = self.app_with([response(calls=[{
            "call_id": "call_3", "name": "control_device",
            "arguments": {"device_id": "bedroom_light", "action": "turn_on"},
        }])])
        client = app.test_client()
        action = client.post("/api/v1/ai/chat", json={"message": "開燈"}).get_json()[
            "data"
        ]["pending_actions"][0]
        app.extensions["services"].repository.update_pending_action(
            action["action_id"],
            {"expires_at": datetime.now(timezone.utc) - timedelta(seconds=1)},
        )
        result = client.post(f"/api/v1/ai/actions/{action['action_id']}/confirm")
        self.assertEqual(result.status_code, 409)

    def test_unknown_tool_and_invalid_arguments(self):
        for call in (
            {"call_id": "bad_1", "name": "delete_everything", "arguments": {}},
            {
                "call_id": "bad_2", "name": "control_device",
                "arguments": {
                    "device_id": "bedroom_light", "action": "turn_on",
                    "shell": "bad",
                },
            },
        ):
            app, _ = self.app_with([response(calls=[call])])
            result = app.test_client().post("/api/v1/ai/chat", json={"message": "test"})
            self.assertEqual(result.status_code, 422)

    def test_missing_configuration_does_not_break_startup(self):
        app = create_app({
            "TESTING": True, "USE_MOCK_REPOSITORY": True,
            "AI_PROVIDER": "openai", "OPENAI_API_KEY": "", "OPENAI_MODEL": "",
        })
        result = app.test_client().post("/api/v1/ai/chat", json={"message": "test"})
        self.assertEqual(result.status_code, 503)

    def test_provider_fallback_is_labeled(self):
        class BrokenProvider:
            name = "openai"
            def generate_response(self, *args):
                raise AIProviderError()

        app = create_app({
            "TESTING": True, "USE_MOCK_REPOSITORY": True,
            "AI_PROVIDER": "mock", "AI_FALLBACK_TO_MOCK": True,
        })
        app.extensions["services"].ai_chat.provider = BrokenProvider()
        result = app.test_client().post("/api/v1/ai/chat", json={"message": "test"})
        self.assertEqual(result.get_json()["data"]["provider"], "mock_fallback")

    def test_openai_provider_uses_responses_api_settings(self):
        fake = FakeResponses([response("ok")])
        provider = OpenAiProvider({
            "OPENAI_API_KEY": "test", "OPENAI_MODEL": "test-model",
            "OPENAI_STORE_RESPONSES": False, "OPENAI_TIMEOUT_SECONDS": 1,
            "OPENAI_MAX_OUTPUT_TOKENS": 100,
        }, FakeClient(fake))
        provider.generate_response("instructions", "input", [])
        self.assertFalse(fake.calls[0]["store"])
        self.assertEqual(fake.calls[0]["max_output_tokens"], 100)
        self.assertFalse(fake.calls[0]["parallel_tool_calls"])

    def test_timeout_is_sanitized_by_api(self):
        timeout_error = type("APITimeoutError", (Exception,), {})()
        fake = FakeResponses(error=timeout_error)
        app = create_app({
            "TESTING": True, "USE_MOCK_REPOSITORY": True,
            "AI_PROVIDER": "openai", "OPENAI_API_KEY": "test",
            "OPENAI_MODEL": "test-model", "OPENAI_CLIENT": FakeClient(fake),
        })
        result = app.test_client().post("/api/v1/ai/chat", json={"message": "test"})
        self.assertEqual(result.status_code, 504)
        self.assertNotIn("APITimeoutError", result.get_data(as_text=True))

    def test_session_history_is_persisted(self):
        app, _ = self.app_with([response("hello")])
        client = app.test_client()
        session_id = client.post(
            "/api/v1/ai/chat", json={"message": "hi"}
        ).get_json()["data"]["session_id"]
        history = client.get(
            f"/api/v1/ai/sessions/{session_id}/messages"
        ).get_json()["data"]
        self.assertEqual([item["role"] for item in history], ["user", "assistant"])

    def test_sanitizer_removes_secrets_nulls_and_database_ids(self):
        app, fake = self.app_with([response("ok")])
        sanitizer = app.extensions["services"].ai_context_sanitizer
        cleaned = sanitizer.sanitize({
            "environment": {
                "id": 1, "api_key": "secret", "value": 2, "missing": None,
            }
        })
        self.assertEqual(cleaned, {"environment": {"value": 2}})
        app.test_client().post("/api/v1/ai/chat", json={"message": "test"})
        self.assertNotIn("secret", fake.calls[0]["input"])

    def test_tool_loop_is_bounded(self):
        repeated = [
            response(calls=[{
                "call_id": f"call_{index}", "name": "get_energy_budget",
                "arguments": {},
            }], response_id=f"resp_{index}")
            for index in range(1, 8)
        ]
        app, fake = self.app_with(repeated, AI_MAX_TOOL_CALLS=2)
        result = app.test_client().post("/api/v1/ai/chat", json={"message": "test"})
        self.assertEqual(result.status_code, 422)
        self.assertLessEqual(len(fake.calls), 3)


if __name__ == "__main__":
    unittest.main()
