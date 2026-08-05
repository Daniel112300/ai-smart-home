# MySQL 8 Database 設計

## 1. 文件目的與範圍

本文件定義 AI Smart Home 在 Raspberry Pi 5 上使用 MySQL 8 的邏輯 Database Schema、關聯、Key、Index 與資料流。內容不包含 SQL、Migration 或 ORM 實作。

## 2. 設計原則

- Table 與 Column 使用英文小寫 `snake_case`。
- 每個主要 Resource 使用獨立 Primary Key；對外 Device 識別使用 `device_id`。
- Foreign Key 維持參照完整性；刪除策略須避免遺失 History 與 Execution Log。
- Current State 與歷史資料分離，避免 Dashboard 查詢掃描大量 History。
- 時間一律以 UTC 儲存，應用層負責顯示時區轉換。
- JSON 類型只保存可變且具明確 Schema 的設定，不取代核心關聯欄位。
- Credential、秘密與完整 AI 敏感內容不得直接寫入一般紀錄。

## 3. ER Diagram

```mermaid
erDiagram
    DEVICE_TEMPLATES ||--o{ DEVICES : defines
    DEVICES ||--o{ DEVICE_CAPABILITIES : supports
    CAPABILITIES ||--o{ DEVICE_CAPABILITIES : assigned
    DEVICES ||--o| DEVICE_STATES : has_current
    DEVICES ||--o{ SENSOR_READINGS : produces
    DEVICES ||--o{ TASKS : receives
    AUTOMATIONS ||--o{ AUTOMATION_ACTIONS : contains
    DEVICES ||--o{ AUTOMATION_ACTIONS : targets
    AUTOMATIONS ||--o{ TASKS : triggers
    TASKS ||--o{ EXECUTION_LOGS : records
    DEVICES ||--o{ DEVICE_REGISTRATIONS : registers
    DEVICE_TEMPLATES ||--o{ DEVICE_REGISTRATIONS : uses
    LOGICAL_PORTS ||--o{ DEVICE_REGISTRATIONS : selected
    DEVICE_REGISTRATIONS ||--o{ SKILL_REGISTRATIONS : creates
    DEVICES ||--o{ SKILL_REGISTRATIONS : owns
    AI_CONVERSATIONS ||--o{ AI_MESSAGES : contains
```

## 4. Table Summary

| Table | 目的 | Retention |
|---|---|---|
| `device_templates` | 定義可註冊的 Device Template 與設定 Schema | 長期 |
| `devices` | 保存正式 Device 基本資料與註冊狀態 | 長期；建議停用取代直接刪除 |
| `capabilities` | 定義系統允許的 Capability | 長期 |
| `device_capabilities` | 建立 Device 與 Capability 多對多關係 | 隨 Device |
| `device_states` | 保存每個 Device 的 Current State | 每 Device 一筆 |
| `sensor_readings` | 保存溫度、濕度、人體存在等時間序列資料 | 【待確認】 |
| `automations` | 保存 Automation 規則與啟用狀態 | 長期 |
| `automation_actions` | 保存 Automation 依序執行的 Device Action | 隨 Automation |
| `tasks` | 保存手動、排程、Automation 與 AI 產生的 Task | 【待確認】 |
| `execution_logs` | 保存每次執行階段、結果與錯誤 | 【待確認】 |
| `logical_ports` | 保存 UI 可選的邏輯 Port 與占用狀態 | 長期 |
| `device_registrations` | 保存 Dynamic Device 註冊流程與測試結果 | 【待確認】 |
| `skill_registrations` | 保存 Skill 版本、驗證結果與 Device 關聯 | 長期 |
| `ai_conversations` | 保存 AI Chat Conversation Metadata | 【待確認】 |
| `ai_messages` | 保存必要的 AI Chat Message 與處理狀態 | 【待確認】 |
| `system_settings` | 保存非敏感、可由系統管理的設定 | 長期 |

## 5. Table Definition

以下 Type 為 MySQL 8 邏輯型別建議；長度與精度可在實作 Review 時依測試調整，但不得改變欄位語意。

### 5.1 `device_templates`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `device_template_id` | BIGINT UNSIGNED | PK | no | 內部識別 |
| `template_key` | VARCHAR(64) | UQ | no | Template 英文識別 |
| `name` | VARCHAR(100) | — | no | 顯示名稱 |
| `configuration_schema` | JSON | — | no | 可接受設定的結構規格 |
| `enabled` | BOOLEAN | — | no | 是否可用 |
| `created_at` | DATETIME(6) | — | no | 建立時間 |
| `updated_at` | DATETIME(6) | — | no | 更新時間 |

### 5.2 `devices`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `device_pk` | BIGINT UNSIGNED | PK | no | Database 內部 Key |
| `device_id` | VARCHAR(64) | UQ | no | 對外 Device ID |
| `device_template_id` | BIGINT UNSIGNED | FK | no | → `device_templates` |
| `name` | VARCHAR(100) | — | no | 顯示名稱 |
| `registration_status` | VARCHAR(32) | IDX | no | 註冊狀態 |
| `connection_status` | VARCHAR(32) | IDX | no | 連線狀態 |
| `enabled` | BOOLEAN | IDX | no | 是否啟用 |
| `last_seen_at` | DATETIME(6) | IDX | yes | 最後回報時間 |
| `created_at` | DATETIME(6) | — | no | 建立時間 |
| `updated_at` | DATETIME(6) | — | no | 更新時間 |

### 5.3 `capabilities`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `capability_id` | BIGINT UNSIGNED | PK | no | 內部識別 |
| `capability_key` | VARCHAR(64) | UQ | no | Capability 識別 |
| `name` | VARCHAR(100) | — | no | 顯示名稱 |
| `action_schema` | JSON | — | no | 允許 Action 與參數規格 |
| `state_schema` | JSON | — | no | State 結構規格 |

### 5.4 `device_capabilities`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `device_pk` | BIGINT UNSIGNED | PK, FK | no | → `devices` |
| `capability_id` | BIGINT UNSIGNED | PK, FK | no | → `capabilities` |
| `configuration` | JSON | — | no | 此 Device 的 Capability 設定 |

Composite Primary Key：`device_pk` + `capability_id`。

### 5.5 `device_states`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `device_pk` | BIGINT UNSIGNED | PK, FK | no | → `devices`，每 Device 一筆 |
| `state_data` | JSON | — | no | Current State |
| `state_version` | BIGINT UNSIGNED | — | no | 並行更新版本 |
| `reported_at` | DATETIME(6) | IDX | no | Hardware 回報時間 |
| `updated_at` | DATETIME(6) | — | no | Database 更新時間 |

### 5.6 `sensor_readings`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `sensor_reading_id` | BIGINT UNSIGNED | PK | no | 讀值識別 |
| `device_pk` | BIGINT UNSIGNED | FK, IDX | no | → `devices` |
| `metric` | VARCHAR(32) | IDX | no | `temperature`、`humidity`、`presence` 等 |
| `numeric_value` | DECIMAL(12,4) | — | yes | 數值型讀值 |
| `boolean_value` | BOOLEAN | — | yes | 布林型讀值 |
| `unit` | VARCHAR(16) | — | yes | 單位 |
| `recorded_at` | DATETIME(6) | IDX | no | 量測時間 |

同一筆僅能使用符合 Metric 的 Value Column，規則由 Backend 驗證。

### 5.7 `automations`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `automation_id` | BIGINT UNSIGNED | PK | no | Automation 識別 |
| `name` | VARCHAR(100) | — | no | 名稱 |
| `trigger_type` | VARCHAR(32) | IDX | no | 觸發類型 |
| `trigger_configuration` | JSON | — | no | 觸發設定 |
| `conditions` | JSON | — | no | 條件集合 |
| `enabled` | BOOLEAN | IDX | no | 是否啟用 |
| `next_run_at` | DATETIME(6) | IDX | yes | 下次預計執行時間 |
| `created_at` | DATETIME(6) | — | no | 建立時間 |
| `updated_at` | DATETIME(6) | — | no | 更新時間 |

### 5.8 `automation_actions`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `automation_action_id` | BIGINT UNSIGNED | PK | no | 識別 |
| `automation_id` | BIGINT UNSIGNED | FK, IDX | no | → `automations` |
| `device_pk` | BIGINT UNSIGNED | FK, IDX | no | → `devices` |
| `sequence_no` | INT UNSIGNED | UQ* | no | 執行順序 |
| `action` | VARCHAR(64) | — | no | Action 名稱 |
| `parameters` | JSON | — | no | Action 參數 |

Unique：`automation_id` + `sequence_no`。

### 5.9 `tasks`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `task_id` | CHAR(36) | PK | no | Task 對外識別 |
| `device_pk` | BIGINT UNSIGNED | FK, IDX | yes | → `devices` |
| `automation_id` | BIGINT UNSIGNED | FK, IDX | yes | → `automations` |
| `source` | VARCHAR(32) | IDX | no | Task 來源 |
| `action` | VARCHAR(64) | — | no | Action |
| `parameters` | JSON | — | no | 參數 |
| `request_key` | VARCHAR(128) | UQ | yes | 重複提交控制 |
| `status` | VARCHAR(32) | IDX | no | Task Status |
| `scheduled_at` | DATETIME(6) | IDX | yes | 預定時間 |
| `started_at` | DATETIME(6) | — | yes | 開始時間 |
| `completed_at` | DATETIME(6) | — | yes | 完成時間 |
| `created_at` | DATETIME(6) | IDX | no | 建立時間 |

### 5.10 `execution_logs`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `execution_log_id` | BIGINT UNSIGNED | PK | no | Log 識別 |
| `task_id` | CHAR(36) | FK, IDX | no | → `tasks` |
| `stage` | VARCHAR(64) | IDX | no | 執行階段 |
| `status` | VARCHAR(32) | IDX | no | 結果狀態 |
| `error_code` | VARCHAR(64) | IDX | yes | API Error Code |
| `message` | VARCHAR(500) | — | yes | 安全化訊息 |
| `details` | JSON | — | yes | 非敏感細節 |
| `created_at` | DATETIME(6) | IDX | no | 紀錄時間 |

### 5.11 `logical_ports`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `logical_port_id` | BIGINT UNSIGNED | PK | no | 內部識別 |
| `port_key` | VARCHAR(64) | UQ | no | UI 使用的邏輯 Port |
| `port_type` | VARCHAR(32) | IDX | no | Port 類型 |
| `allowed_device_types` | JSON | — | no | 允許的 Template |
| `occupied` | BOOLEAN | IDX | no | 是否占用 |
| `enabled` | BOOLEAN | IDX | no | 是否允許使用 |

實際 GPIO 對應不儲存在一般 UI 可修改欄位；管理方式依 Hardware Specification。

### 5.12 `device_registrations`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `registration_id` | CHAR(36) | PK | no | 註冊識別 |
| `requested_device_id` | VARCHAR(64) | IDX | no | 預計 Device ID |
| `device_template_id` | BIGINT UNSIGNED | FK | no | → `device_templates` |
| `logical_port_id` | BIGINT UNSIGNED | FK | no | → `logical_ports` |
| `configuration` | JSON | — | no | 已驗證設定 |
| `stage` | VARCHAR(32) | IDX | no | 目前階段 |
| `status` | VARCHAR(32) | IDX | no | 結果狀態 |
| `error_code` | VARCHAR(64) | — | yes | 失敗原因 |
| `device_pk` | BIGINT UNSIGNED | FK | yes | 成功後 → `devices` |
| `created_at` | DATETIME(6) | IDX | no | 建立時間 |
| `completed_at` | DATETIME(6) | — | yes | 完成時間 |

### 5.13 `skill_registrations`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `skill_registration_id` | BIGINT UNSIGNED | PK | no | 識別 |
| `registration_id` | CHAR(36) | FK, IDX | no | → `device_registrations` |
| `device_pk` | BIGINT UNSIGNED | FK, IDX | yes | → `devices` |
| `skill_key` | VARCHAR(128) | IDX | no | ESP-Claw Skill 識別 |
| `skill_version` | VARCHAR(32) | — | no | 版本 |
| `validation_status` | VARCHAR(32) | IDX | no | 語法與測試結果 |
| `checksum` | VARCHAR(128) | — | no | Skill 一致性驗證 |
| `created_at` | DATETIME(6) | — | no | 建立時間 |

Database 不保存可由 Backend 任意執行的 Lua 原始內容；正式保存位置【待確認】。

### 5.14 `ai_conversations` 與 `ai_messages`

| Table.Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `ai_conversations.conversation_id` | CHAR(36) | PK | no | Conversation 識別 |
| `ai_conversations.title` | VARCHAR(200) | — | yes | 顯示標題 |
| `ai_conversations.created_at` | DATETIME(6) | IDX | no | 建立時間 |
| `ai_messages.ai_message_id` | BIGINT UNSIGNED | PK | no | Message 識別 |
| `ai_messages.conversation_id` | CHAR(36) | FK, IDX | no | → `ai_conversations` |
| `ai_messages.role` | VARCHAR(16) | — | no | Message Role |
| `ai_messages.content` | TEXT | — | no | 經資料政策允許的內容 |
| `ai_messages.task_id` | CHAR(36) | FK | yes | 關聯 Task |
| `ai_messages.created_at` | DATETIME(6) | IDX | no | 建立時間 |

### 5.15 `system_settings`

| Column | Type | Key | Null | 說明 |
|---|---|---|---:|---|
| `setting_key` | VARCHAR(128) | PK | no | 設定識別 |
| `setting_value` | JSON | — | no | 非敏感設定值 |
| `updated_at` | DATETIME(6) | — | no | 更新時間 |

## 6. Foreign Key 與刪除原則

- Template、Capability 或 Device 被引用時不得直接刪除，優先使用 `enabled` 停用。
- Automation 刪除時可連帶刪除其 `automation_actions`，但既有 Task 與 Execution Log 保留。
- Device 移除後，Sensor、Task、Execution Log 與 Registration History 必須可追蹤；實作採停用或保留快照【待確認】。
- Registration 未成功時不得建立正式 Device 關聯。

## 7. Index Recommendation

| Query | 建議 Index |
|---|---|
| Device 清單 | `devices(enabled, registration_status, connection_status)` |
| Device 最後在線 | `devices(last_seen_at)` |
| Sensor History | `sensor_readings(device_pk, metric, recorded_at)` |
| Scheduler | `automations(enabled, next_run_at)`、`tasks(status, scheduled_at)` |
| Task History | `tasks(device_pk, created_at)`、`tasks(status, created_at)` |
| Execution Trace | `execution_logs(task_id, created_at)` |
| Registration Queue | `device_registrations(status, created_at)` |
| Port Availability | `logical_ports(enabled, occupied, port_type)` |
| AI Conversation | `ai_messages(conversation_id, created_at)` |

Index 最終選擇須以實際 Query Plan 與資料量驗證，避免重複或低選擇性 Index。

## 8. Data Flow

```mermaid
sequenceDiagram
    participant HW as ESP32-S3
    participant BE as Flask Backend
    participant DB as MySQL 8
    participant UI as Vue 3
    HW->>BE: State／Sensor Result
    BE->>DB: 更新 Current State
    BE->>DB: 新增 Sensor Reading／Execution Log
    UI->>BE: 查詢 Dashboard／History
    BE->>DB: 查詢對應資料
    DB-->>BE: 結果
    BE-->>UI: 統一 JSON Response
```

- Fixed Action：先建立 Task，再執行 Hardware Action，最後更新 Task、Execution Log 與 Current State。
- Dynamic Registration：先建立 Registration，通過安全與 Skill 測試後，於單一一致性邊界建立 Device、Capability 與 Skill Registration。
- Automation：Scheduler 讀取到期規則後建立 Task，不直接修改 Device State。

## 9. Transaction 與一致性

- 建立 Automation 與其 Action 必須具原子性。
- Dynamic Device 正式註冊的 Device、Capability、Port 占用與 Skill Registration 必須一致成功或失敗。
- Hardware 執行成功但 Database 更新失敗時，必須記錄可補償狀態，不得假設 State 一致。
- `state_version` 用於避免舊回報覆蓋新 State。
- Database 與 Hardware 的跨系統一致性採最終一致；重試與補償策略【待確認】。

## 10. 備份、Retention 與安全

- MySQL 8 備份頻率、保留份數、還原演練與儲存位置【待確認】。
- Sensor、Execution Log、Task、Registration 與 AI Message Retention【待確認】。
- Authentication Credential 與 OpenAI API Secret 不得存入一般設定或 Log。
- Database Account 權限、加密與網路存取規則【待確認】。

## 11. 待確認事項

- MySQL 8 部署、備份與還原方式。
- Enum 採用方式與狀態值治理。
- Device 刪除與歷史保留策略。
- Lua Skill 正式保存位置。
- AI Message 資料政策。
- 資料量、Partition 與 Archive 門檻。
- Database Authentication、Account 與 Encryption。
## Device 與 Port Registry 擴充

Migration `005_device_port_registry.sql` 在不刪除既有 Device、Adapter 與 Control History 的前提下：

- 擴充 `devices`：Device Key、Category、Connection、Assigned Port、Provisioning Source／Status、Metadata、錯誤、Mock Skill Reference 與測試狀態。
- 擴充 `device_capabilities`：一個 Device 可有多個 Capability，並保存 `properties_json`。
- 新增 `ports`：Logical Port、受控 GPIO mapping、相容類型／Capability、Electrical Mode、Status 與 Assigned Device。
- 新增 `device_provisioning_history`：保存 draft、Port、Skill reference、測試、啟用、失敗與取消階段。

`devices.assigned_port_id` 與 `ports.assigned_device_id` 用於 Registry ownership；Provisioning Service 必須以 transaction 同步更新 Device、Port 與 History。JSON 欄位使用 MySQL 8 JSON Type，時間以 UTC 保存。
## Sensor Telemetry Schema 擴充

Migration `006_sensor_telemetry.sql` 保留既有 `sensor_readings` Primary Key、舊欄位與資料，新增 Device、Sensor Key、Capability、型別化 Value、Unit、Quality、Controller、Source、Measured／Received Time、Raw Payload 與 Idempotency Key。

新增：

- `sensor_status`：Sensor Device 的狀態、Last Seen、Last Valid Reading、Error 與 Consecutive Failures。
- `controller_status`：Controller 狀態、Firmware、Uptime、RSSI、Free Heap、Response Time 與檢查時間。

型別化欄位使用 `value_numeric`、`value_boolean`、`value_text`；禁止將 `27.2°C` 寫入 Value。Database 使用 UTC，Frontend 顯示 Asia/Taipei。
## Automation Engine Schema

Migration `007_automation_engine.sql` 擴充 `automation_rules`，並建立：

- `automation_executions`：保存 trigger、condition result、context、狀態與錯誤。
- `automation_execution_actions`：保存每個 Device Action、前後 State、結果及 `control_history_id`。
- `automation_engine_status`：singleton Engine／Scheduler 狀態。

`conditions_json`、`actions_json`、`days_of_week_json` 使用 MySQL 8 JSON。Database Timestamp 使用 UTC；Rule timezone 預設為 `Asia/Taipei`。Execution 與 Action 皆有 Foreign Key 及查詢索引。
## AI Decision Engine Schema

Migration `010_ai_decision_engine.sql` 建立 `energy_budget`、`energy_usage`、`energy_prediction`、`comfort_preferences`、`schedule_cache`、`weather_cache`、`decision_context` 與 `decision_history`。

Context、Analysis、Suggested Tool 與 Execution 使用 MySQL 8 JSON；Timestamp 使用 UTC；Decision History 以 Foreign Key 連結 Decision Context，並依時間、Confidence 與 Source 建立 Index。
