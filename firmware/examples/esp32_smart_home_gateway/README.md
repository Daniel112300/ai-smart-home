# ESP32 Smart Home Gateway Example

此範例只定義 Raspberry Pi 與 ESP32-S3 之間的 Hardware API 骨架。

- 不包含 GPIO 編號。
- 不包含 Wi-Fi 密碼、IP 或 API Token。
- 不包含 IR Raw Code。
- `executeDeviceAction` 與 `readSensors` 必須由 Hardware Developer 依正式 Port Mapping 實作。
- 正式環境必須驗證 `Authorization: Bearer <token>`。

支援端點：

- `GET /health`
- `GET /status`
- `GET /sensors`
- `POST /devices/{device_key}/actions`
- `POST /voice/audio`（保留介面）
