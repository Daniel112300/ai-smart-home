# Hardware Specification

## 1. 文件目的與範圍

本文件定義 Raspberry Pi 5、ESP32-S3、ESP-Claw、Sensor、Relay、IR 與 Port/GPIO Abstraction 的目標架構、責任及安全原則。本文件不指定實際 GPIO 編號、接線圖、電路值、韌體、Lua 或通訊實作。

## 2. Hardware Architecture

```mermaid
flowchart TD
    UI[Vue 3 Web Frontend] --> PI[Raspberry Pi 5]
    PI -->|Fixed Control Interface 待確認| ESP[ESP32-S3 Runtime]
    PI -->|Dynamic Device Interface 待確認| CLAW[ESP-Claw Edge Runtime]
    CLAW --> SAFE[Port / GPIO Safety Check]
    CLAW --> SKILL[Lua Skill Build & Test]
    ESP --> HAL[Hardware Abstraction]
    SAFE --> HAL
    SKILL --> HAL
    HAL --> RELAY[Relay / LED / Buzzer]
    HAL --> IR[IR Device]
    HAL --> SENSOR[Temperature / Humidity / Presence Sensor]
    ESP -->|State & Result| PI
    CLAW -->|Registration Result| PI
```

## 3. Raspberry Pi 5 Architecture

Raspberry Pi 5 定位為系統主機與中央控制中心。

| 負責 | 不負責 |
|---|---|
| 執行 Flask Backend、AI Agent、Scheduler 與 Automation | 直接輸出硬體電訊號 |
| 執行 MySQL 8 與資料持久化管理 | 直接驅動 GPIO、RMT、UART 或 I2C |
| 接收 Vue 3 Request 並驗證 Task | 取代 ESP32-S3 的即時硬體控制 |
| 選擇 Fixed 或 Dynamic Device Channel | 未經驗證執行 AI 產生的硬體需求 |
| 呼叫 ESP32-S3 與 ESP-Claw並統一回傳結果 | 將 Credential 或敏感設定暴露給 Edge Runtime |

Raspberry Pi 5 與兩個 Edge Interface 的實體或網路通訊方式【待確認】。

## 4. ESP32-S3 Architecture

ESP32-S3 定位為 Fixed Device 的固定硬體控制器與即時執行端。

### 4.1 責任

- 接收已驗證的結構化 Task。
- 執行 GPIO、RMT、UART 或 I2C Hardware Action。
- 控制 Relay、LED、風扇、蜂鳴器與 IR Device。
- 讀取 Temperature、Humidity 與 Presence Sensor。
- 回傳 Device State、Sensor Data、Execution Result 與明確錯誤。
- 執行緊急停止、硬體保護、必要短時間倒數與網路離線時基本備援。

### 4.2 邊界

- 不執行高階自然語言理解、OpenAI API、MySQL 8 或長期 Scheduler。
- 不自行建立未經註冊的 Device。
- 不把「已送出」當成「執行成功」；必須回報實際結果或未知狀態。

## 5. ESP-Claw Role

ESP-Claw 定位為執行於 ESP32-S3 環境、服務 Dynamic Device Channel 的 Edge Runtime。

| 負責 | 不負責 |
|---|---|
| 解析經 Backend 驗證的新增 Device Task | 所有 Fixed Device 日常控制 |
| 檢查邏輯 Port、GPIO 資源、占用與衝突 | Raspberry Pi 5 的高階 AI 推理 |
| 選擇 Device Template 與 Capability | Scheduler 與 MySQL 8 |
| 建立、驗證與測試 Lua Skill | Web UI |
| 管理 Edge 端 Device Registry | 未經檢查執行任意程式 |
| 回傳註冊階段、結果與錯誤 | 自行使用未授權 GPIO |

ESP-Claw 的 Device Registry 必須與 Backend 的正式 Device 資料同步；一致性與復原流程【待確認】。

## 6. Fixed Control Channel

```mermaid
sequenceDiagram
    participant UI as Vue 3
    participant PI as Raspberry Pi 5
    participant ESP as ESP32-S3
    participant D as Device
    UI->>PI: Device Action Request
    PI->>PI: 驗證 Device、Capability、Action
    PI->>ESP: 結構化 Fixed Task
    ESP->>ESP: 硬體安全檢查
    ESP->>D: GPIO / RMT / UART / I2C
    D-->>ESP: State / Sensor Result
    ESP-->>PI: Execution Result
    PI-->>UI: 統一 Response
```

- 僅供已註冊 Fixed Device 使用。
- 每次控制不建立 Lua Skill、不經 ESP-Claw。
- 目標為穩定、快速、低延遲與可預測。
- ESP32-S3 離線或逾時時，Backend 必須回報失敗或未知，不得假裝成功。

## 7. Dynamic Device Channel

```mermaid
sequenceDiagram
    participant UI as Vue 3
    participant PI as Raspberry Pi 5
    participant C as ESP-Claw
    participant H as Hardware
    UI->>PI: Device Registration Request
    PI->>PI: 驗證 Template 與邏輯 Port
    PI->>C: Registration Task
    C->>C: Port / GPIO / Capability Check
    C->>C: Build & Validate Lua Skill
    C->>H: Controlled Test
    H-->>C: Test Result
    C-->>PI: Registration Result
    PI-->>UI: 完成或明確錯誤
```

- 只用於新增、重新設定或重建 Device Capability。
- 測試成功前不得加入正式 Device 清單。
- 成功後 Device 轉入 Fixed Control Channel。
- 失敗時須釋放暫用資源，既有 Fixed Device 不受影響。

## 8. Hardware Communication Flow

| Interface | 用途 | Payload 原則 | 狀態 |
|---|---|---|---|
| Raspberry Pi 5 ↔ ESP32-S3 | Fixed Task、State、Sensor、Result | 結構化、具 Task ID、可驗證 | 通訊方式【待確認】 |
| Raspberry Pi 5 ↔ ESP-Claw | Registration、Stage、Test、Error | 結構化、具 Registration ID | 通訊方式【待確認】 |
| ESP32-S3 ↔ IR Device | IR 發送 | 由已註冊 Capability 限制 | 使用 RMT |
| ESP32-S3 ↔ Digital Device | 開關或數位 State | 經 Hardware Abstraction | GPIO |
| ESP32-S3 ↔ Sensor | Sensor Reading | 含 Metric、Value、Unit、Time | UART／I2C／Digital【依型號】 |

所有 Command 必須能關聯 Task 或 Registration；Timeout、Retry、Acknowledgement 與 Idempotency【待確認】。

## 9. Sensor Specification

| Sensor | 量測 | 原型／目標 | Interface | 規格待確認 |
|---|---|---|---|---|
| DHT11 | Temperature、Humidity | 目前原型 | Digital | 取樣頻率、精度、更新間隔 |
| DHT22 | Temperature、Humidity | 預計 Template／升級選項 | Digital | 是否取代 DHT11、型號與校正 |
| LD2410 | Presence State | 目前原型與預計 Template | UART | Baud Rate、範圍、靈敏度與 Timeout |

Sensor Reading 必須包含 Device ID、Metric、Value、Unit、量測時間與有效性。錯誤值不得被當作正常資料寫入 Current State。

## 10. Relay、IR 與 GPIO Abstraction

### 10.1 Logical Port

- UI 與一般 API 只使用 Logical Port，不接收一般使用者輸入實際 GPIO。
- Logical Port 對應允許的 Interface、Mode、Device Template 與占用狀態。
- 實際 Port Mapping 由受控 Hardware Configuration 管理，內容【待確認】。

### 10.2 Relay

- 只提供經 Capability 定義的開關 Action。
- Relay、馬達與高電流 Device 不得由 GPIO 直接供電。
- 預設安全 State、上電 State、斷線 State 與最大操作頻率【待確認】。

### 10.3 IR

- IR Device 透過 RMT 發送已註冊的控制資料。
- 支援的 Protocol、Carrier、Code Learning、Code Storage 與重送規則【待確認】。
- IR 發送完成不必然代表 Device State 已改變；無回授時應標示推定 State。

### 10.4 GPIO

- GPIO 必須由白名單、Mode、占用與衝突規則共同驗證。
- 禁止一般使用者、AI Agent 或任意 Lua Skill直接指定未授權 GPIO。
- 實際編號、Pull-up／Pull-down、電壓與電流限制【待確認】。

## 11. Hardware Safety Principles

- Safety First：安全檢查失敗即拒絕執行。
- Fail Safe：離線、Timeout 或未知 State 時採安全預設，不回報虛假成功。
- Resource Ownership：同一 Port/GPIO 不得被衝突占用。
- Controlled Skill：Lua Skill 必須通過語法、資源、Timeout 與實機測試。
- Electrical Isolation：高電流負載使用適當 Driver、Relay、隔離與外部電源。
- Traceability：所有 Action、測試、錯誤與 Registry 變更可追蹤。
- Recoverability：失敗註冊可取消、清除暫存設定並釋放資源。
- Local Protection：網路中斷時保留緊急停止、硬體保護與必要基本備援。

正式 GPIO 白名單、接線、電氣規格、保險與緊急停止設計【待確認】。

## 12. Offline 與 Failure Behavior

| Failure | 必要行為 |
|---|---|
| ESP32-S3 Offline | Fixed Task 失敗；前端顯示離線；保留 Execution Log |
| ESP-Claw Failure | 不註冊 Device；回傳失敗階段；釋放暫用資源 |
| Raspberry Pi 5 Offline | Web、AI 與長期 Scheduler 暫停；ESP32-S3 只保留基本安全邏輯 |
| Sensor Invalid | 不覆蓋有效 Current State；標記讀取錯誤 |
| Partial Hardware Success | 回報實際階段與未知 State，等待查詢或復原 |

## 13. Future Hardware Expansion

- 新 Sensor、Actuator 或 Protocol 必須先新增 Hardware Specification、Template 與 Capability。
- 未來可擴充更多 ESP32-S3 Node，但 Addressing、Discovery 與 Ownership【待確認】。
- Home Assistant、其他 Edge Gateway、Energy Meter 與 Mobile App Hardware Setup【待確認】。
- Future Hardware 不得繞過 Flask、雙通道、Logical Port 與安全檢查。

## 14. 待確認事項

- Raspberry Pi 5 與 ESP32-S3／ESP-Claw 的正式通訊方式。
- 實際 Logical Port 與 GPIO Mapping。
- GPIO 白名單、電氣值與接線圖。
- Device Template 最終清單。
- DHT11／DHT22 最終選型。
- IR Protocol 與 Code Storage。
- ESP32-S3 離線備援範圍。
- Skill Sandbox、Timeout、保存、版本與回復方式。
## 開發版 Port Registry

第一版 Seed 提供 PORT A、PORT B、PORT C、PORT D。一般使用者與前端只使用 `port_key`／`display_name`；`gpio_number`、`secondary_gpio_number`、Interface 與 Electrical Mode 由 Backend Port Registry 管理。

所有 Seed Port 的 `metadata_json` 均包含：

```json
{
  "development_mapping": true,
  "requires_hardware_confirmation": true
}
```

這些 GPIO 只是開發示例，不代表最終接線。正式 GPIO 白名單、保留清單、電氣模式與接線必須依最終 ESP32-S3 板型由 Hardware Developer 確認。MockEspClawClient 不會操作任何 GPIO、建立 Lua 或修改 Firmware。
## ESP32 Sensor Hardware API Contract

固定智慧盒子預期提供：

- `GET /status`
- `GET /sensors`
- 選配 `GET /sensors/{sensor_key}`

目前 Repository 只完成 Flask Client、Mock Client 與 Contract，沒有修改 ESP32 Firmware。實機接線後仍須確認 Firmware Endpoint、Controller ID、Host、Port、Sensor Key、取樣時間與 DHT／Presence 硬體規格。

Poll 與 Push 都不得繞過 SensorService。Sensor Hardware API 不屬於 ESP-Claw Dynamic Device Channel，也不改變已定義的雙通道規則。
