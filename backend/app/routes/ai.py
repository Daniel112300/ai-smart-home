from flask import Blueprint, current_app, request

from app.utils.responses import error_response, success_response


ai_blueprint = Blueprint("ai", __name__)


@ai_blueprint.post("/ai/messages")
def send_message():
    body = request.get_json(silent=True) or {}
    message = body.get("message", "").strip()
    if not message:
        return error_response("請輸入訊息。", "VALIDATION_FAILED", 422)
    result = current_app.extensions["services"].ai_chat.reply(message)
    current_app.extensions["services"].repository.add_history({
        "history_type": "ai_interaction",
        "device_id": None,
        "action": "chat",
        "status": "success",
        "message": message,
    })
    return success_response(result)
