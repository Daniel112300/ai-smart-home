from datetime import datetime, timezone
from uuid import uuid4

from app.providers.speech.base import SpeechProviderError


class VoiceValidationError(Exception):
    pass


class VoiceService:
    ALLOWED_TYPES = {
        "audio/wav", "audio/x-wav", "audio/webm", "audio/mpeg",
        "audio/mp4", "audio/x-m4a",
    }

    def __init__(self, speech, agent, repository, config):
        self.speech = speech
        self.agent = agent
        self.repository = repository
        self.max_bytes = config["MAX_AUDIO_FILE_MB"] * 1024 * 1024
        self.esp32_token = config["ESP32_VOICE_TOKEN"]
        self.voice_mode = config["VOICE_MODE"]
        self.wake_word = config["VOICE_WAKE_WORD"]
        self.store_transcript = config["STORE_VOICE_TRANSCRIPT"]

    def transcribe(self, audio, filename, content_type, source="web"):
        self._validate(audio, filename, content_type)
        started = datetime.now(timezone.utc)
        request_id = uuid4().hex
        result = self.speech.transcribe_audio(audio, filename, content_type)
        self.repository.add_voice_request({
            "request_id": request_id, "source": source,
            "transcript": result["transcript"] if self.store_transcript else None,
            "provider": result["provider"],
            "duration_ms": round(
                (datetime.now(timezone.utc) - started).total_seconds() * 1000, 2
            ),
        })
        return {**result, "request_id": request_id}

    def agent_input(self, audio, filename, content_type, source="web", session_id=None):
        transcription = self.transcribe(audio, filename, content_type, source)
        response = self.agent.handle_input({
            "input_type": "voice", "content": transcription["transcript"],
            "source": source, "session_id": session_id, "metadata": {},
        })
        return {
            "transcript": transcription["transcript"],
            "assistant_message": response["assistant_message"],
            "pending_actions": response["pending_actions"],
            "execution_result": None,
            "audio_available": False,
            "audio_url": None,
            "session_id": response["session_id"],
        }

    def synthesize(self, text):
        if not text or len(text) > 2000:
            raise VoiceValidationError("TTS 文字長度不正確。")
        result = self.speech.synthesize_speech(text)
        return {
            **result,
            "audio_available": bool(result.get("audio")),
            "audio_url": (
                f"data:{result['content_type']};base64,{result['audio']}"
                if result.get("audio") else None
            ),
        }

    def _validate(self, audio, filename, content_type):
        if not audio or len(audio) > self.max_bytes:
            raise VoiceValidationError("Audio 檔案為空或超過大小限制。")
        if content_type not in self.ALLOWED_TYPES:
            raise VoiceValidationError("不支援的 Audio Content-Type。")
        extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if extension not in {"wav", "webm", "mp3", "m4a"}:
            raise VoiceValidationError("不支援的 Audio 格式。")
