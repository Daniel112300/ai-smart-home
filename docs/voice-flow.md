# Voice Flow

```mermaid
flowchart LR
    Mic["Web Push-to-Talk / ESP32"] --> Validate["Audio Validation"]
    Validate --> STT["SpeechProvider.transcribe_audio"]
    STT --> Agent["AIAgentService.handle_input"]
    Agent --> Gate["Confirmation / Autonomous Policy"]
    Agent --> TTS["SpeechProvider.synthesize_speech"]
```

支援 WAV、WebM、MP3、M4A，並驗證 Content-Type、副檔名與檔案大小。瀏覽器與 ESP32 不取得 OpenAI API Key。預設不保存 Audio，也不保存 Transcript；Log 不可包含音訊或完整 Transcript。

目前 Wake Word 模式以 `push_to_talk` 為安全 Demo fallback。ESP32 Wake Word 僅保留 Adapter/Metadata 介面。
