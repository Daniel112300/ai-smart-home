from flask import Blueprint, current_app, request

from app.providers.speech.base import SpeechProviderError
from app.services.voice_service import VoiceValidationError
from app.utils.responses import error_response, success_response


voice_blueprint = Blueprint("voice", __name__)


def _audio():
    upload = request.files.get("audio")
    if not upload:
        raise VoiceValidationError("缺少 audio 檔案。")
    return upload.read(), upload.filename or "audio.webm", upload.content_type or ""


@voice_blueprint.post("/voice/transcribe")
def transcribe():
    try:
        return success_response(
            current_app.extensions["services"].voice.transcribe(*_audio())
        )
    except VoiceValidationError as error:
        return error_response(str(error), "INVALID_AUDIO", 422)
    except SpeechProviderError:
        return error_response("Speech Provider 無法使用。", "SPEECH_UNAVAILABLE", 503)


@voice_blueprint.post("/voice/agent")
def voice_agent():
    try:
        return success_response(
            current_app.extensions["services"].voice.agent_input(
                *_audio(), session_id=request.form.get("session_id")
            )
        )
    except VoiceValidationError as error:
        return error_response(str(error), "INVALID_AUDIO", 422)
    except SpeechProviderError:
        return error_response("Speech Provider 無法使用。", "SPEECH_UNAVAILABLE", 503)


@voice_blueprint.post("/voice/synthesize")
def synthesize():
    try:
        body = request.get_json(silent=True) or {}
        return success_response(
            current_app.extensions["services"].voice.synthesize(body.get("text", ""))
        )
    except VoiceValidationError as error:
        return error_response(str(error), "INVALID_TEXT", 422)
    except SpeechProviderError:
        return error_response("Speech Provider 無法使用。", "SPEECH_UNAVAILABLE", 503)


@voice_blueprint.post("/voice/esp32")
def esp32_voice():
    services = current_app.extensions["services"]
    expected = services.voice.esp32_token
    supplied = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if not expected or supplied != expected:
        return error_response("ESP32 Voice authentication failed。", "UNAUTHORIZED", 401)
    try:
        result = services.voice.agent_input(
            *_audio(), source="esp32", session_id=request.form.get("session_id")
        )
        return success_response(result)
    except VoiceValidationError as error:
        return error_response(str(error), "INVALID_AUDIO", 422)
    except SpeechProviderError:
        return error_response("Speech Provider 無法使用。", "SPEECH_UNAVAILABLE", 503)
