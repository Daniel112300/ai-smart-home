import base64
import io

from app.providers.speech.base import BaseSpeechProvider, SpeechProviderError


class OpenAiSpeechProvider(BaseSpeechProvider):
    name = "openai"

    def __init__(self, config, client=None):
        self.api_key = config["OPENAI_API_KEY"]
        self.transcription_model = config["SPEECH_TRANSCRIPTION_MODEL"]
        self.tts_model = config["SPEECH_TTS_MODEL"]
        self.voice = config["SPEECH_TTS_VOICE"]
        self.client = client

    def _client(self):
        if not self.api_key:
            raise SpeechProviderError("OpenAI API Key 未設定。")
        if self.client is None:
            from openai import OpenAI
            self.client = OpenAI(api_key=self.api_key, max_retries=2)
        return self.client

    def transcribe_audio(self, audio, filename, content_type):
        if not self.transcription_model:
            raise SpeechProviderError("Speech transcription model 未設定。")
        stream = io.BytesIO(audio)
        stream.name = filename
        try:
            result = self._client().audio.transcriptions.create(
                model=self.transcription_model, file=stream,
            )
        except Exception as error:
            raise SpeechProviderError("Speech transcription 失敗。") from error
        return {"provider": self.name, "transcript": result.text}

    def synthesize_speech(self, text):
        if not self.tts_model or not self.voice:
            raise SpeechProviderError("Speech TTS model 或 voice 未設定。")
        try:
            result = self._client().audio.speech.create(
                model=self.tts_model, voice=self.voice, input=text,
                response_format="mp3",
            )
            content = result.read() if hasattr(result, "read") else result.content
        except Exception as error:
            raise SpeechProviderError("Speech synthesis 失敗。") from error
        return {
            "provider": self.name, "text": text, "content_type": "audio/mpeg",
            "audio": base64.b64encode(content).decode(),
        }

    def health_check(self):
        configured = bool(
            self.api_key and self.transcription_model and self.tts_model and self.voice
        )
        return {
            "provider": self.name,
            "status": "Connected" if configured else "Disconnected",
            "available": configured,
        }
