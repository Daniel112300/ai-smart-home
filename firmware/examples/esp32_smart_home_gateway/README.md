# Legacy ESP32 Smart Home HTTP Gateway

本 Firmware 將舊 **ESP32 DevKit V1** 作為固定設備控制 Gateway，提供 Raspberry Pi Flask 可呼叫的 HTTP API，並保留既有 Serial 操作。它不屬於 ESP32-S3／ESP-Claw 動態設備通道。

## 功能

- COOLIX 冷氣開啟、關閉與 17～30°C 溫度設定。
- GPIO25 測試 LED 開關（未確認 Relay 極性）。
- DHT11 溫濕度，每 3 秒非阻塞更新。
- LD2410 OUT 腳位即時有人／無人狀態。
- IR 接收模式，使用 `millis()` 在 30 秒後結束。
- Port 80 JSON HTTP API。
- Wi-Fi 斷線後非阻塞式重新連線。
- Serial 與 HTTP 共用相同硬體控制函式。

## 硬體與 GPIO

Arduino IDE 的 Board 請選擇：

`ESP32 Arduino > ESP32 Dev Module`

本範例目標為 ESP32 DevKit V1，不是 ESP32-S3。

| 功能 | GPIO | 說明 |
|---|---:|---|
| DHT11 Data | 4 | 溫濕度 |
| IR Send | 26 | COOLIX 冷氣控制 |
| IR Receive | 27 | IR 訊號接收 |
| Test LED | 25 | `/light/on`、`/light/off` |
| LD2410 OUT | 13 | `HIGH` 有人、`LOW` 無人 |

## 所需 Libraries

- ESP32 Arduino Core（包含 `WiFi.h`、`WebServer.h`）
- ArduinoJson 7.x
- DHT sensor library by Adafruit
- Adafruit Unified Sensor（DHT library dependency）
- IRremoteESP8266

## Wi-Fi 設定

1. 複製同資料夾的 `config.example.h`。
2. 將副本命名為 `config.h`。
3. 填入本地 Wi-Fi：

```cpp
#pragma once

#define WIFI_SSID "YOUR_WIFI_SSID"
#define WIFI_PASSWORD "YOUR_WIFI_PASSWORD"
```

`config.h` 已由 Repository 的 `.gitignore` 排除，不可提交真實密碼。開機後會立即嘗試連線，成功時 Serial Monitor 會顯示 IP。斷線時每 5 秒重新發起連線，不使用永久阻塞的 `while`。

Serial Monitor 設定為 `115200 baud` 及 Newline。

## Serial 指令

| 指令 | 動作 |
|---|---|
| `n` | 開啟冷氣 |
| `f` | 關閉冷氣 |
| `ta 25` | 設定冷氣為 25°C（17～30°C） |
| `1` | 開啟 GPIO25 測試 LED |
| `0` | 關閉 GPIO25 測試 LED |
| `ir` | 啟用 IR 接收 30 秒 |
| `th` | 顯示最後一次有效溫濕度 |
| `hd` | 切換 LD2410 狀態變化輸出 |
| `help` | 顯示說明 |

## HTTP API

所有回應的 `Content-Type` 均為 `application/json`。

| Method | Path | 用途 |
|---|---|---|
| GET | `/health` | Gateway、Wi-Fi 與 uptime |
| GET | `/status` | 感測值、冷氣與燈具完整狀態 |
| GET | `/sensors` | 最後一次感測值 |
| POST | `/ac/on` | 開啟冷氣 |
| POST | `/ac/off` | 關閉冷氣 |
| POST | `/ac/temperature` | 設定冷氣溫度 |
| POST | `/light/on` | 開啟 GPIO25 測試 LED |
| POST | `/light/off` | 關閉 GPIO25 測試 LED |

已知路徑使用錯誤 Method 時回傳 HTTP 405 與 `METHOD_NOT_ALLOWED`；未知路徑回傳 HTTP 404 與 `NOT_FOUND`。

### Health 範例

```json
{
  "success": true,
  "message": "ESP32 gateway online",
  "data": {
    "device_id": "smart_box_01",
    "status": "online",
    "uptime_seconds": 123,
    "wifi_rssi": -55,
    "ip_address": "192.168.1.100"
  }
}
```

### Status 範例

```json
{
  "success": true,
  "message": "Current device status",
  "data": {
    "device_id": "smart_box_01",
    "temperature": 27.2,
    "humidity": 63.0,
    "presence": true,
    "sensor_valid": true,
    "measured_at_ms": 123456,
    "ac": { "power": true, "temperature": 25 },
    "light": { "power": false }
  }
}
```

### 設定冷氣溫度

Request：

```json
{
  "temperature": 25
}
```

缺少 Body、無效 JSON、缺少或非整數 `temperature`、以及超出 17～30°C 都會回傳 HTTP 400 JSON 錯誤。

## PowerShell 測試

```powershell
Invoke-RestMethod `
  -Uri "http://ESP32_IP/health"

Invoke-RestMethod `
  -Method Post `
  -Uri "http://ESP32_IP/ac/on"

Invoke-RestMethod `
  -Method Post `
  -Uri "http://ESP32_IP/ac/temperature" `
  -ContentType "application/json" `
  -Body '{"temperature":25}'

Invoke-RestMethod `
  -Uri "http://ESP32_IP/status"
```

## Flask Backend 設定與相容性

既有 `Esp32HttpDeviceAdapter` 可用以下設備設定直接呼叫冷氣開關：

| 欄位 | 值 |
|---|---|
| `controller_host` | ESP32 顯示的 IP |
| `controller_port` | `80` |
| `control_path_on` | `/ac/on` |
| `control_path_off` | `/ac/off` |
| `status_path` | `/health` |
| `controller_http_method` | `POST` |
| `allow_simulation_when_offline` | 依展示環境選擇 `true` 或 `false` |

目前 Adapter 的 `execute_action()` 只處理 `turn_on`／`turn_off`，不能直接傳送 `/ac/temperature` 的 JSON Body。建議在獨立的 `feat/backend-device-capabilities` 分支加入最小的溫度 Capability 支援。

目前 Sensor polling client 預期的是 Backend 專用 `controller_id`、ISO 8601 `timestamp` 與 `readings[]` 格式，和本任務指定的 `/status`、`/sensors` Gateway 格式不同。應由 Backend 分支新增最小轉換，不在 Firmware 分支修改 Backend。

## 感測更新規則

- DHT11 每 3 秒讀取一次，HTTP Request 只回傳快取值，不直接讀 DHT。
- DHT11 失敗時保留前一次有效溫濕度，並將 `sensor_valid` 設為 `false`。
- `measured_at_ms` 是最後一次成功讀取時的 `millis()`。
- LD2410 直接使用 `digitalRead(RADAR_PIN)`：`HIGH` 代表有人，`LOW` 代表無人。
- 本 Firmware 沒有宣稱或實作 10 秒無人確認。

## 待確認：風扇與 Relay

**Fan hardware API pending GPIO/PWM confirmation.**

風扇功能需由硬體成員確認：

- Fan GPIO。
- 使用 Relay 或 PWM。
- PWM Channel。
- 風速 1／2／3 對應 Duty Cycle。

確認後請在 `feat/esp32-fan-control` 分支實作，不可在本 Firmware 猜測 GPIO。

GPIO25 目前控制測試 LED。若改接 Relay，必須先確認 Relay 是 active-high 或 active-low；本版本不假設 Relay 極性。

## 兩塊 ESP32 的職責

| 裝置 | 職責 |
|---|---|
| 舊 ESP32 DevKit V1 | 固定設備日常控制、IR、LED／Relay、DHT11、LD2410、HTTP Gateway |
| 新 ESP32-S3／ESP-Claw | 新增設備、Lua Skill、Capability、Port／GPIO 安全檢查、設備註冊與測試 |

本 Firmware 不包含 ESP-Claw、Lua Skill、動態 Provisioning、AI 或語音功能。
