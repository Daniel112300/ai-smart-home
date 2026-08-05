# 系統模組設計

## 1. 文件目的與範圍

本文件定義 AI Smart Home 的目標模組、責任、邊界、相依關係與 Owner。名詞定義以 `01_terminology.md` 為準；本文件不描述實作程式碼。

## 2. 模組總覽

```mermaid
flowchart LR
    U[使用者] --> FE[Vue 3 Web Frontend]
    FE --> API[Flask REST API]
    API --> APP[Application Services]
    APP --> AI[AI Agent Service]
    APP --> AUTO[Automation & Scheduler]
    APP --> DEV[Device Service]
    APP --> REG[Device Registration Service]
    APP --> HIST[History & Log Service]
    DEV --> FC[Fixed Control Adapter]
    REG --> DC[Dynamic Device Adapter]
    FC --> ESP[ESP32-S3]
    DC --> CLAW[ESP-Claw]
    ESP --> HW[Device & Sensor]
    CLAW --> HW
    APP --> DB[(MySQL 8)]
```

## 3. 模組定義

| 模組 | 主要責任 | 不負責 | 主要介面 |
|---|---|---|---|
| Web Frontend | Dashboard、Device、Automation、History、AI Chat、Settings 與錯誤呈現 | AI 推理、Database 存取、硬體控制 | Flask REST API |
| REST API | 驗證 Request、呼叫 Application Service、統一 Response 與 Error | 業務決策、GPIO 操作 | JSON over HTTP |
| Device Service | Device 查詢、State 管理、Action 驗證與 Fixed Device Task 協調 | 直接操作 GPIO、建立 Skill | Fixed Control Adapter、Database Module |
| Device Registration Service | Dynamic Device 建立、測試、註冊與失敗復原流程 | 日常 Device 控制 | Dynamic Device Adapter、Database Module |
| AI Agent Service | 理解自然語言、產生結構化 Task、協助 Automation | 繞過驗證、直接控制 GPIO、執行任意 Skill | Application Services、OpenAI API |
| Automation Service | 管理條件、Action 與啟用狀態 | 計時觸發、直接硬體控制 | Scheduler、Device Service |
| Scheduler | 固定時間、延遲 Task 與條件檢查的觸發 | AI 推理、長期資料保存、GPIO 操作 | Automation Service、Device Service |
| History & Log Service | 查詢 State 歷史、Task 與 Execution Log | 執行 Action | Database Module |
| Database Module | 封裝 MySQL 8 持久化與交易邊界 | UI、AI 推理、硬體控制 | Application Services |
| Fixed Control Adapter | 將已驗證 Task 送往 ESP32-S3並轉換結果 | 新 Device 註冊、Skill 建立 | Hardware Control Interface【待確認】 |
| Dynamic Device Adapter | 將新增 Device Task 送往 ESP-Claw並追蹤階段 | 日常 Device 控制 | ESP-Claw Interface【待確認】 |
| ESP32-S3 Runtime | Fixed Device 即時控制、Sensor 讀取、基本安全與離線備援 | AI 推理、長期排程、Database | GPIO、RMT、UART、I2C |
| ESP-Claw Runtime | Port/GPIO 檢查、Capability 選擇、Lua Skill 建立與測試、Device Registry | 每次日常控制、Scheduler、Database | Dynamic Device Adapter、Hardware Abstraction |
| External AI Service | 回應 AI Agent 的模型請求 | 系統授權、硬體安全決策 | OpenAI API |

## 4. Backend 模組邊界

```mermaid
flowchart TD
    C[API Controller] --> AS[Application Service]
    AS --> DS[Domain Services]
    DS --> P[Persistence Interface]
    DS --> F[Fixed Control Interface]
    DS --> D[Dynamic Device Interface]
    P --> M[(MySQL 8)]
    F --> E[ESP32-S3]
    D --> R[ESP-Claw]
```

- API Controller 只處理 HTTP 與 JSON 邊界。
- Application Service 協調單一 Use Case 與交易範圍。
- Domain Service 執行 Device、Task、Action、Automation 與註冊規則。
- Persistence Interface 隔離業務規則與 MySQL 8 存取細節。
- Hardware Interface 隔離 Backend 與實際硬體通訊方式。
- AI Agent 產生的 Task 必須回到 Application Service 驗證，不得直接進入 Hardware Interface。

## 5. 控制通道關係

### 5.1 Fixed Control Channel

`Web Frontend → REST API → Device Service → Fixed Control Adapter → ESP32-S3 → Device`

只處理已註冊 Device 的日常 Action、State 與 Sensor 讀取；目標為穩定、快速、低延遲、可預測。

### 5.2 Dynamic Device Channel

`Web Frontend → REST API → Device Registration Service → Dynamic Device Adapter → ESP-Claw → Skill 測試 → Device Registry`

只處理新增、重新設定或重建 Capability。成功後同步系統 Device 資料，日常控制轉入 Fixed Control Channel。

## 6. 資料所有權

| 資料 | Write Owner | Read Consumer |
|---|---|---|
| Device 與 Capability | Device Service／Device Registration Service | Frontend、AI Agent、Automation |
| Current State | Device Service | Dashboard、Automation、AI Agent |
| Sensor History | History & Log Service | History、Dashboard、AI Agent |
| Automation | Automation Service | Scheduler、Frontend |
| Task 與 Execution Log | Application Service／History & Log Service | History、Frontend、System Architect |
| Skill 註冊資訊 | Device Registration Service | ESP-Claw Adapter、Device Service |

## 7. Responsibility Matrix

| 模組 | System Architect | Frontend Developer | Backend Developer | Hardware Developer |
|---|---|---|---|---|
| Architecture 與介面規格 | A/R | C | C | C |
| Web Frontend | C | A/R | C | I |
| Flask REST API 與 Application Services | C | C | A/R | I |
| AI Agent、Automation、Scheduler、MySQL 8 | C | I | A/R | I |
| ESP32-S3 Runtime | C | I | C | A/R |
| ESP-Claw Runtime 與 Skill | C | I | C | A/R |
| 跨模組整合 | A/R | R | R | R |

`A`：Accountable；`R`：Responsible；`C`：Consulted；`I`：Informed。

## 8. 共同規則

- Frontend 只能透過 Flask 存取系統功能。
- 模組不得直接存取其他模組擁有的資料表。
- 所有硬體 Action 必須通過業務驗證與硬體安全檢查。
- 重要 Task、Action、註冊結果與錯誤必須可追蹤。
- Fixed 與 Dynamic Device Channel 不得混用。

## 9. Future Modules

| 模組 | 目的 | 狀態 |
|---|---|---|
| Mobile App | 提供 Web 以外的使用者入口，仍只連接 Flask | 【待確認】 |
| Notification Service | 提供重要事件與故障通知 | 【待確認】 |
| Home Assistant Adapter | 與外部智慧家庭平台整合 | 【待確認】 |
| Cloud Deployment | 提供遠端部署或服務能力 | 【待確認】 |

Future Module 不得繞過 Single Backend Entry、雙通道與硬體安全原則。

## 10. 待確認事項

- Raspberry Pi 5 與 ESP32-S3 的正式通訊方式。
- Raspberry Pi 5 與 ESP-Claw 的正式呼叫方式。
- Hardware Interface 的 Timeout、Retry 與 Idempotency 規則。
- OpenAI API 模型、資料邊界與失敗策略。
- Future Module 的優先順序。
## Device Registry、Port Registry 與 Provisioning 模組

| 模組 | 責任 | 邊界 |
|---|---|---|
| Device Registry | 保存 Device Key、Capability、Adapter、Provisioning 與 Fixed Control 狀態；提供 AI／Automation 查詢介面 | 不解析 GPIO、不建立 Skill |
| Port Registry | 管理 Logical Port、Interface、Capability 相容性、GPIO mapping 與占用狀態 | UI 不直接取得或提交 GPIO |
| PortValidationService | 驗證 Port 狀態、Device Type、Capability、GPIO 衝突與保留 GPIO | 不執行硬體控制 |
| DeviceProvisioningService | 協調 draft、Port 保留、Mock 測試、啟用、失敗與取消 transaction | 不承擔 Active Device 日常控制 |
| EspClawClient | 定義建立、測試、移除 Skill 與狀態查詢介面 | 本階段只有 MockEspClawClient，未連接真實 ESP-Claw |

Fixed Control Channel 與 Dynamic Device Channel 保持分離。只有 `provisioning_status = active` 且 `enabled = true` 的 Device 可交由 DeviceControlService；DeviceControlService 不呼叫 EspClawClient。
## Sensor Telemetry Pipeline 模組

| 模組 | 責任 | 不負責 |
|---|---|---|
| Esp32HardwareClient | 依固定 Contract 取得 Controller Status 與 Sensor Readings；處理 HTTP、Timeout 與 Payload 錯誤 | 修改 ESP32 Firmware |
| MockEsp32HardwareClient | 模擬正常、高溫、無人、離線、Timeout 與 Invalid Payload | 假裝真實硬體已連線 |
| SensorService | Registry 驗證、單位標準化、範圍、去重、持久化、Health 與 Automation Context | 直接顯示 UI、執行 Automation |
| Sensor Repository | Transaction、Latest、History、Sensor Status 與 Controller Status | 驗證 HTTP Request |

資料只可經 `ESP32 Hardware API → Flask Sensor Route → SensorService → Repository → MySQL 8`。Frontend、Automation 與未來 AI 不直接存取 ESP32 或 Sensor Table。
## Automation Engine 模組

| 模組 | 責任 | 邊界 |
|---|---|---|
| AutomationService | Rule CRUD、啟用／停用、結構化 AI Agent 介面 | 不執行 Device Action |
| ConditionEvaluator | 驗證及判斷白名單 Condition | 不使用 `eval()`，不執行任意程式 |
| AutomationEngine | Rule gate、cooldown、lock、冪等、Action 與 Execution 紀錄 | 不直接操作硬體或資料表 |
| AutomationScheduler | 週期呼叫 Sensor／Schedule evaluation | 不包含規則判斷 |
| DeviceControlService | 執行 Automation Device Action | 為唯一固定設備控制入口 |

Automation Context 僅由 `SensorService.get_automation_context()` 提供。未來 AI Agent 僅能呼叫 AutomationService 的結構化介面，不得產生或執行 SQL、Python、GPIO 或任意 URL。
## AI Decision Engine 模組

| 模組 | 責任 |
|---|---|
| BudgetService | 提供今日 Energy Budget 與使用狀態 |
| EnergyEstimatorService | 估算 Device 用電與每日預測 |
| EnvironmentAnalyzerService | 整合室內 Sensor 與室外 Mock Weather |
| PresenceAnalyzerService | 分析 Presence、Idle、Away 與 Occupied Duration |
| ComfortAnalyzerService | 依偏好計算 Comfort Score |
| ScheduleAnalyzerService | 取得 Mock Calendar Context |
| WeatherAnalyzerService | 取得 Mock Weather Context |
| ContextBuilderService | 建立標準 Decision Context |
| DecisionEngineService | 產生 Recommendation、Confidence、Explanation 與 Suggested Tool |

Decision Engine 不直接控制 Device。Suggested Tool 必須標示需確認，後續執行仍須經既有 Service Layer。
