# ESP32 Hardware API

正式環境使用 `Authorization: Bearer <ESP32_API_TOKEN>`。Token、IP 與 URL 不得寫入 Log 或送入 AI。

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Controller health |
| GET | `/status` | Firmware 與 Device 狀態 |
| GET | `/sensors` | Temperature、Humidity、Presence、Motion |
| POST | `/devices/{device_key}/actions` | 執行白名單 Device Action |
| POST | `/voice/audio` | 保留的 ESP32 Voice 上傳介面 |

成功回應包含 `success`、`device`、`action`、`state`、UTC `timestamp`；失敗回應包含 `success=false`、`error_code`、`message`。

Device 白名單為 `air_conditioner`、`fan`、`living_room_light`、`bedroom_light`；Action 白名單為 `turn_on`、`turn_off`。AI 不得提供 GPIO、IR Raw Code、IP 或 URL。
