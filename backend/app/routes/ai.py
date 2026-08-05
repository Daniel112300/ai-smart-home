from flask import Blueprint, current_app, request

from app.ai_exceptions import (
    AIProviderError,
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    ActionExpiredError,
    ToolValidationError,
)
from app.utils.responses import error_response, success_response


ai_blueprint = Blueprint("ai", __name__)


def services():
    return current_app.extensions["services"]


@ai_blueprint.post("/ai/chat")
def chat():
    body = request.get_json(silent=True) or {}
    if body.get("input_type", "text") != "text" or not str(body.get("message", "")).strip():
        return error_response("請輸入文字訊息。", "VALIDATION_FAILED", 422)
    try:
        result = services().ai_chat.chat(
            str(body["message"]).strip(), body.get("session_id")
        )
        return success_response(result)
    except AIProviderUnavailableError:
        return error_response("AI Provider 暫時無法使用。", "AI_PROVIDER_UNAVAILABLE", 503)
    except AIProviderTimeoutError:
        return error_response("AI Provider 回應逾時。", "AI_PROVIDER_TIMEOUT", 504)
    except ToolValidationError as error:
        return error_response(str(error), "TOOL_VALIDATION_FAILED", 422)
    except AIProviderError:
        return error_response("AI Provider 回應無效。", "AI_PROVIDER_ERROR", 502)


@ai_blueprint.post("/ai/messages")
def legacy_chat():
    body = request.get_json(silent=True) or {}
    body["input_type"] = "text"
    if not body.get("message"):
        return error_response("請輸入文字訊息。", "VALIDATION_FAILED", 422)
    result = services().ai_chat.chat(body["message"], body.get("conversation_id"))
    return success_response({
        **result,
        "reply": result["assistant_message"],
        "task": {"status": "succeeded", "type": "conversation"},
    })


@ai_blueprint.get("/ai/sessions")
def list_sessions():
    return success_response(services().conversations.list())


@ai_blueprint.post("/ai/sessions")
def create_session():
    body = request.get_json(silent=True) or {}
    return success_response(
        services().conversations.create(str(body.get("title") or "新對話").strip()),
        status=201,
    )


@ai_blueprint.get("/ai/sessions/<session_id>/messages")
def list_messages(session_id):
    if not services().conversations.get(session_id):
        return error_response("找不到 Session。", "SESSION_NOT_FOUND", 404)
    return success_response(services().conversations.messages(session_id))


@ai_blueprint.get("/ai/actions/pending")
def pending_actions():
    return success_response(
        services().confirmations.pending(request.args.get("session_id"))
    )


@ai_blueprint.post("/ai/actions/<action_id>/confirm")
def confirm_action(action_id):
    try:
        result = services().ai_chat.confirm(action_id)
    except ActionExpiredError as error:
        return error_response(str(error), "ACTION_EXPIRED", 409)
    except AIProviderTimeoutError:
        return error_response("Action 已執行，但 AI 最終回應逾時。", "AI_PROVIDER_TIMEOUT", 504)
    except AIProviderError:
        return error_response("Action 已執行，但 AI 最終回應失敗。", "AI_PROVIDER_ERROR", 502)
    if not result:
        return error_response("找不到 Action。", "ACTION_NOT_FOUND", 404)
    return success_response(result)


@ai_blueprint.post("/ai/actions/<action_id>/reject")
def reject_action(action_id):
    result = services().confirmations.reject(action_id)
    if not result:
        return error_response("找不到 Action。", "ACTION_NOT_FOUND", 404)
    return success_response(result)
