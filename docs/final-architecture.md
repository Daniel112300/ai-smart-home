# Final Architecture

```mermaid
flowchart LR
    Input["Text / Voice / Autonomous Event"] --> Agent["AIAgentService"]
    Agent --> Context["Decision Context + Memory"]
    Agent --> Tools["ToolRegistryService"]
    Tools --> Validation["ToolArgumentValidator"]
    Validation --> Gate["ConfirmationService / AutonomousPolicyService"]
    Gate --> Device["DeviceControlService"]
    Device --> Hardware["HardwareProvider"]
    Hardware --> ESP32["ESP32-S3"]
```

AI 只能處理自然語言、Context、Tool 名稱與已驗證參數。GPIO、IR Raw Code、ESP32 IP、HTTP URL、Relay Pin 與憑證不得進入 AI Context 或 Tool Arguments。

Text、Voice 與 Autonomous 最終共用 `AIAgentService.handle_input()`。AI、Calendar、Weather、Speech、Hardware 均可使用 Mock；未設定真實 Provider 時 Flask 仍可啟動。
