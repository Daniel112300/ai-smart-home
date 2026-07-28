# REST API 規格

## 1. 文件目的與範圍

本文件定義 Vue 3 Web Frontend 與 Flask Backend 之間的 REST API Contract。內容為設計規格，不包含 Flask 實作、程式碼或硬體通訊協定。

REST API 由 Flask Backend 提供；持久化資料由 Backend 統一存取 MySQL 8，Web Frontend 不直接連接 Database。

## 2. 共通規則

| 項目 | 規則 |
|---|---|
| Base Path | `/api/v1` |
| Transport | HTTP／HTTPS；正式部署方式【待確認】 |
| Media Type | `application/json` |
| JSON Key | `snake_case` |
| URL | 英文小寫；多字資源使用連字號 |
| Time | ISO 8601，儲存與交換使用 UTC |
| Device ID | 英文小寫與底線，例如 `living_room_ac` |
| Collection | 使用複數名詞 |
| Pagination | `page` 從 1 起算；`page_size` 預設 20、上限 100 |

URL 表示 Resource；Action 只在無法以標準 CRUD 清楚表達時使用子資源，例如 `/actions`、`/test`。

## 3. Authentication

【待確認】

Authentication、Authorization、Session、Credential 傳遞方式與權限角色尚未決定。未確認前，不得假設任何 Token 或驗證技術。

## 4. 共通 Response

### 4.1 成功

```json
{
    "success": true,
    "data": {},
    "meta": {
        "request_id": "req_01",
        "timestamp": "2026-07-20T10:00:00Z"
    }
}
```

Collection 的 `meta` 另包含 `page`、`page_size`、`total_items` 與 `total_pages`。

### 4.2 失敗

```json
{
    "success": false,
    "error": {
        "code": "device_offline",
        "message": "Device 無法連線。",
        "details": {}
    },
    "meta": {
        "request_id": "req_01",
        "timestamp": "2026-07-20T10:00:00Z"
    }
}
```

`message` 可供 UI 顯示；`details` 只放可安全揭露的欄位級或階段資訊，不回傳內部 Exception、Credential 或 Stack Trace。

## 5. HTTP Status Code

| Status | 使用情境 |
|---|---|
| `200 OK` | 查詢、更新、Action 或測試成功 |
| `201 Created` | Resource 建立成功 |
| `202 Accepted` | 非同步 Task 已接受，尚未完成 |
| `204 No Content` | 刪除成功且無 Response Body |
| `400 Bad Request` | JSON、Query 或欄位格式錯誤 |
| `401 Unauthorized` | 尚未通過 Authentication【待確認】 |
| `403 Forbidden` | 已識別但無權執行【待確認】 |
| `404 Not Found` | Resource 不存在 |
| `409 Conflict` | State、Port、GPIO 或識別值衝突 |
| `422 Unprocessable Content` | 格式正確但業務規則驗證失敗 |
| `503 Service Unavailable` | ESP32-S3、ESP-Claw、AI 或必要服務不可用 |
| `500 Internal Server Error` | 未預期的 Backend 錯誤 |

## 6. Error Code

| Code | HTTP Status | 說明 |
|---|---:|---|
| `invalid_request` | 400 | Request 格式錯誤 |
| `validation_failed` | 422 | 欄位或業務規則不成立 |
| `authentication_required` | 401 | 需要 Authentication【待確認】 |
| `permission_denied` | 403 | 權限不足【待確認】 |
| `resource_not_found` | 404 | 指定 Resource 不存在 |
| `device_id_conflict` | 409 | Device ID 已存在 |
| `device_offline` | 503 | ESP32-S3 或 Device 無法連線 |
| `device_action_unsupported` | 422 | Device 不支援該 Action |
| `device_registration_failed` | 422 | Dynamic Device 註冊失敗 |
| `port_not_found` | 422 | 邏輯 Port 不存在 |
| `port_occupied` | 409 | Port 已被使用 |
| `gpio_not_allowed` | 422 | GPIO 不在允許範圍 |
| `skill_validation_failed` | 422 | Skill 語法或測試失敗 |
| `automation_conflict` | 409 | Automation 規則衝突 |
| `ai_service_unavailable` | 503 | AI 服務暫時不可用 |
| `hardware_timeout` | 503 | Hardware Interface 逾時 |
| `DEVICE_CONTROLLER_OFFLINE` | 503 | ESP32 HTTP Controller 無法連線 |
| `DEVICE_CONTROLLER_TIMEOUT` | 504 | ESP32 HTTP Controller 回應逾時 |
| `DEVICE_CONTROLLER_ERROR` | 502 | ESP32 HTTP Controller 回傳錯誤或無效內容 |
| `internal_error` | 500 | 未預期錯誤 |

## 7. Resource Model

### 7.1 Device Summary

| Field | Type | Required | 說明 |
|---|---|---:|---|
| `device_id` | string | yes | Device 唯一識別 |
| `name` | string | yes | 顯示名稱 |
| `device_type` | string | yes | Device Template 類型 |
| `registration_status` | string | yes | `pending`、`testing`、`registered`、`failed` |
| `connection_status` | string | yes | `online`、`offline`、`unknown` |
| `state` | object | yes | Current State |
| `capabilities` | array | yes | 支援的 Capability |
| `updated_at` | string | yes | 最後更新時間 |

### 7.2 Task Summary

| Field | Type | Required | 說明 |
|---|---|---:|---|
| `task_id` | string | yes | Task 識別 |
| `device_id` | string | conditional | Device Task 必填 |
| `action` | string | yes | 要執行的 Action |
| `parameters` | object | no | Action 參數 |
| `source` | string | yes | `manual`、`automation`、`scheduler`、`ai_agent` |
| `status` | string | yes | `pending`、`running`、`succeeded`、`failed`、`cancelled` |
| `created_at` | string | yes | 建立時間 |
| `completed_at` | string | no | 完成時間 |

## 8. Endpoint Specification

### 8.1 Dashboard

| Method | Path | 說明 | Success |
|---|---|---|---|
| GET | `/api/v1/dashboard` | 取得 Device、Sensor、Automation 與近期錯誤摘要 | 200 |

### 8.2 Device 與 State

| Method | Path | 說明 | Success |
|---|---|---|---|
| GET | `/api/v1/devices` | 分頁查詢 Device | 200 |
| GET | `/api/v1/devices/{device_id}` | 取得單一 Device | 200 |
| PATCH | `/api/v1/devices/{device_id}` | 更新允許修改的顯示設定 | 200 |
| DELETE | `/api/v1/devices/{device_id}` | 移除 Device 設定；安全條件依 Hardware Specification | 204 |
| GET | `/api/v1/devices/{device_id}/state` | 取得 Current State | 200 |
| GET | `/api/v1/devices/{device_id}/capabilities` | 取得 Capability | 200 |
| GET | `/api/v1/devices/{device_id}/controller-status` | 主動檢查 Device Controller 狀態 | 200 |
| POST | `/api/v1/devices/{device_id}/actions` | 執行 Fixed Device `turn_on`／`turn_off` Action | 200 |
| POST | `/api/v1/devices/{device_id}/enable` | 啟用 Device | 200 |
| POST | `/api/v1/devices/{device_id}/disable` | 停用 Device | 200 |

Action Request：

```json
{
    "action": "turn_on",
    "source": "device_page",
    "parameters": {},
    "request_key": "client_unique_key"
}
```

`source` 支援 `dashboard`、`device_page`、`automation` 與 `ai_chat`。成功 Response 的 `data` 向後相容地回傳更新後的 `device` 與 `simulated`，並增加 `adapter` 與 `controller_status`。`simulated=false` 代表 ESP32 HTTP 真實控制成功；Controller 離線但允許 Fallback 時回傳 `simulated=true`。

Device 不存在時回傳 `404 DEVICE_NOT_FOUND`；Device 已停用時，`turn_on`／`turn_off` 回傳 `409 DEVICE_DISABLED`。每次成功操作必須更新 Device State 並新增 Control History。

所有 API Timestamp 使用 UTC ISO 8601，必須包含 `Z` 或 UTC Offset；顯示時區由 Web Frontend 統一轉換為 Asia/Taipei。

### 8.3 Dynamic Device Registration

| Method | Path | 說明 | Success |
|---|---|---|---|
| GET | `/api/v1/device-templates` | 取得可用 Device Template | 200 |
| GET | `/api/v1/ports` | 取得邏輯 Port 與可用狀態 | 200 |
| POST | `/api/v1/device-registrations` | 建立 Dynamic Device 註冊 Task | 202 |
| GET | `/api/v1/device-registrations/{registration_id}` | 查詢註冊階段與結果 | 200 |
| POST | `/api/v1/device-registrations/{registration_id}/test` | 重新執行安全檢查與測試 | 202 |
| DELETE | `/api/v1/device-registrations/{registration_id}` | 取消或清除未完成註冊 | 204 |

Registration Request：

```json
{
    "device_id": "desk_lamp",
    "name": "書桌燈",
    "device_template": "relay",
    "logical_port": "port_01",
    "configuration": {}
}
```

`configuration` 的允許欄位由 Device Template 定義；一般使用者不得提交實際 GPIO。

### 8.4 Task

| Method | Path | 說明 | Success |
|---|---|---|---|
| GET | `/api/v1/tasks` | 分頁查詢 Task | 200 |
| GET | `/api/v1/tasks/{task_id}` | 取得 Task 與最新結果 | 200 |
| POST | `/api/v1/tasks/{task_id}/cancel` | 取消尚可取消的 Task | 200 |

### 8.5 Automation

| Method | Path | 說明 | Success |
|---|---|---|---|
| GET | `/api/v1/automations` | 分頁查詢 Automation | 200 |
| POST | `/api/v1/automations` | 建立 Automation | 201 |
| GET | `/api/v1/automations/{automation_id}` | 取得單一 Automation | 200 |
| PUT | `/api/v1/automations/{automation_id}` | 完整更新 Automation | 200 |
| PATCH | `/api/v1/automations/{automation_id}/state` | 啟用或停用 | 200 |
| DELETE | `/api/v1/automations/{automation_id}` | 刪除 Automation | 204 |

Automation Request：

```json
{
    "name": "節能控制",
    "trigger": {
        "type": "schedule",
        "configuration": {}
    },
    "conditions": [],
    "actions": [
        {
            "device_id": "living_room_ac",
            "action": "turn_off",
            "parameters": {}
        }
    ],
    "enabled": true
}
```

Trigger、Condition 與 Action 的正式允許值由 Capability 與 Automation 規格驗證。

### 8.6 History 與 Execution Log

| Method | Path | 說明 | Success |
|---|---|---|---|
| GET | `/api/v1/history/device-states` | 查詢 Device State 歷史 | 200 |
| GET | `/api/v1/history/sensor-readings` | 查詢 Sensor 歷史 | 200 |
| GET | `/api/v1/execution-logs` | 查詢 Execution Log | 200 |
| GET | `/api/v1/execution-logs/{execution_log_id}` | 取得單筆執行細節 | 200 |

支援 `device_id`、`status`、`start_at`、`end_at` 與分頁參數；不支援的 Filter 必須回傳 `invalid_request`。

### 8.7 AI Chat

| Method | Path | 說明 | Success |
|---|---|---|---|
| POST | `/api/v1/ai/messages` | 傳送自然語言並取得回答或待確認 Task | 200／202 |

```json
{
    "conversation_id": "conversation_01",
    "message": "關閉客廳冷氣"
}
```

AI 產生的硬體 Task 仍須通過 Device、Action、授權與安全驗證；AI 服務失效不得影響基本 Fixed Device 手動控制。

### 8.8 Settings 與 System Status

| Method | Path | 說明 | Success |
|---|---|---|---|
| GET | `/api/v1/settings` | 取得允許前端呈現的系統設定 | 200 |
| PATCH | `/api/v1/settings` | 更新允許修改的系統設定 | 200 |
| GET | `/api/v1/system-status` | 取得 Backend、Database、ESP32-S3、ESP-Claw 與 AI 服務狀態 | 200 |

敏感設定不得以明文回傳；可修改欄位【待確認】。

## 9. Validation 與一致性

- 不存在的 Device、Task、Automation 或 Registration 回傳 `resource_not_found`。
- Device 未註冊不得進入 Fixed Control Channel。
- Dynamic Device 測試失敗不得建立正式 Device。
- Device Action 必須存在於該 Device Capability。
- Backend 不得接受一般使用者提交實際 GPIO。
- 所有重要操作必須產生可關聯的 Task 或 Execution Log。

## 10. 待確認事項

- Authentication 與 Authorization。
- HTTPS 與部署網路邊界。
- `request_key` 保存期限。
- AI Chat 是否採即時串流。
- API Rate Limit。
- Settings 可修改欄位。
- Hardware Interface 的非同步通知方式。
## Device Registry 與 Provisioning API

| Method | Path | 說明 |
|---|---|---|
| GET | `/api/v1/ports` | 查詢 Logical Port；支援 `status`、`device_type`、`capability` |
| GET | `/api/v1/ports/{port_key}` | 查詢單一 Logical Port |
| GET | `/api/v1/device-registry` | 查詢 Registry；支援 `status`、`type`、`capability`、`search` |
| POST | `/api/v1/device-provisioning/drafts` | 建立 draft 並保留 Port |
| POST | `/api/v1/device-provisioning/{device_id}/test` | 使用 MockEspClawClient 建立 reference 並模擬測試 |
| POST | `/api/v1/device-provisioning/{device_id}/activate` | 將通過測試的 Device 標記 active |
| POST | `/api/v1/device-provisioning/{device_id}/cancel` | 取消新增並釋放 Port |
| GET | `/api/v1/device-provisioning/{device_id}` | 查詢新增進度 |
| GET | `/api/v1/device-provisioning/{device_id}/history` | 查詢新增紀錄 |

新增設備錯誤包含 `PORT_NOT_FOUND`、`PORT_NOT_AVAILABLE`、`PORT_NOT_COMPATIBLE`、`GPIO_CONFLICT`、`RESERVED_GPIO`、`INVALID_DEVICE_TYPE`、`INVALID_CAPABILITY`、`DEVICE_NOT_IN_DRAFT`、`DEVICE_TEST_FAILED`、`ESP_CLAW_UNAVAILABLE` 與 `PROVISIONING_CONFLICT`。Response 延續既有統一格式；Timestamp 使用 UTC ISO 8601。
## Sensor Telemetry API

ESP32 Hardware API Contract：

- `GET /status`：Controller ID、Firmware、Uptime、Wi-Fi RSSI、Free Heap 與 UTC Timestamp。
- `GET /sensors`：Controller ID、Readings 與 UTC Timestamp。

Flask API：

| Method | Path | 說明 |
|---|---|---|
| POST | `/api/v1/sensors/ingest` | ESP32 Push；支援 `Idempotency-Key` 與 `X-Sensor-Secret` |
| POST | `/api/v1/sensors/poll` | Flask Poll ESP32／Mock Hardware Client |
| GET | `/api/v1/sensors/latest` | 所有核心 Sensor 最新狀態 |
| GET | `/api/v1/sensors/{sensor_key}/latest` | 單一 Sensor 最新狀態 |
| GET | `/api/v1/sensors/{sensor_key}/history` | Sensor History 與 Filter |
| GET | `/api/v1/environment/latest` | 標準 Environment State |
| GET | `/api/v1/sensor-health` | Online／Stale／Offline／Invalid |
| GET | `/api/v1/controllers/{controller_id}/status` | Sensor Controller 狀態 |

錯誤包含 `SENSOR_CONTROLLER_OFFLINE`、`SENSOR_CONTROLLER_TIMEOUT`、`INVALID_SENSOR_PAYLOAD`、`UNKNOWN_SENSOR`、`SENSOR_NOT_ACTIVE`、`DUPLICATE_READING`、`SENSOR_DATA_STALE`、`SENSOR_AUTH_FAILED` 與 `SENSOR_VALUE_OUT_OF_RANGE`。
## Automation API

| Method | Path | 用途 |
|---|---|---|
| GET／POST | `/api/v1/automations` | Rule 列表／建立 |
| GET／PUT／DELETE | `/api/v1/automations/{rule_id}` | Rule 查詢／更新／刪除 |
| POST | `/api/v1/automations/{rule_id}/enable` | 啟用 Rule |
| POST | `/api/v1/automations/{rule_id}/disable` | 停用 Rule |
| POST | `/api/v1/automations/{rule_id}/test` | 僅驗證 Condition、Device 與 Action |
| POST | `/api/v1/automations/{rule_id}/run` | 手動評估並執行 Action |
| GET | `/api/v1/automations/{rule_id}/history` | Rule Execution History |
| GET | `/api/v1/automation-executions` | Execution 查詢與篩選 |
| GET | `/api/v1/automation-engine/status` | Engine 與 Scheduler 狀態 |
| POST | `/api/v1/automation-engine/evaluate` | 開發環境手動 Evaluate |

Condition 使用 `conditions_json`，Action 使用 `actions_json`。錯誤碼包含 `AUTOMATION_NOT_FOUND`、`INVALID_AUTOMATION_RULE`、`INVALID_CONDITION`、`INVALID_ACTION`、`SENSOR_DATA_UNAVAILABLE`、`DEVICE_NOT_AVAILABLE`、`AUTOMATION_COOLDOWN_ACTIVE`、`AUTOMATION_ALREADY_RUNNING`、`AUTOMATION_EXECUTION_FAILED`、`AUTOMATION_ENGINE_DISABLED`。
## AI Decision API

| Method | Path | 用途 |
|---|---|---|
| GET | `/api/v1/decision/context` | 建立目前 Decision Context |
| GET | `/api/v1/decision/recommendation` | 產生並保存 Mock Recommendation |
| GET | `/api/v1/decision/budget` | 今日 Budget |
| GET | `/api/v1/decision/environment` | Environment Analysis |
| GET | `/api/v1/decision/weather` | Mock Weather |
| GET | `/api/v1/decision/schedule` | Mock Calendar |
| GET | `/api/v1/decision/history` | Decision Timeline |

目前所有 Provider 均為 Mock；API 不接受外部 Provider Credential。
