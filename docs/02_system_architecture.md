# AI Smart Home 系統架構

## 目錄

- [文件目的](#文件目的)
- [文件範圍](#文件範圍)
- [系統目標](#系統目標)
- [高階系統架構](#高階系統架構)
- [系統元件與責任](#系統元件與責任)
- [Fixed Control Channel](#fixed-control-channel)
- [Dynamic Device Channel](#dynamic-device-channel)
- [資料與控制流程](#資料與控制流程)
- [AI Agent 的位置與責任](#ai-agent-的位置與責任)
- [排程與自動化的責任](#排程與自動化的責任)
- [硬體安全責任](#硬體安全責任)
- [現有實作與目標架構的關係](#現有實作與目標架構的關係)
- [架構設計原則](#架構設計原則)
- [模組責任邊界](#模組責任邊界)
- [故障與離線處理原則](#故障與離線處理原則)
- [未來擴充](#未來擴充)
- [待確認事項](#待確認事項)

## 文件目的

本文件定義 **AI Smart Home（AI Agent-based Smart Home Energy-saving Control System，AI Agent 智慧家庭節能控制系統）**的高階系統架構、模組責任、控制通道與安全邊界，作為四人畢業專題後續規格與開發的共同依據。

## 文件範圍

本文件只描述目標架構、主要元件、責任邊界、高階資料與控制流程，以及目前原型與目標架構的關係。本文件不定義實際 API 路徑、JSON Task 格式、SQLite Schema、GPIO 編號或硬體電路細節。

文件中的「目標架構」代表規劃方向，不表示所有功能均已完成；「目前原型」則代表已驗證的既有成果。

## 系統目標

AI Smart Home 的目標是讓使用者透過 Web，未來亦可透過 App，以一般操作介面或自然語言控制智慧家庭 Device，並依溫度、濕度、人體存在狀態與排程執行節能控制。

目標架構採用以下主要技術與執行位置：

| 項目 | 技術或平台 | 定位 |
|---|---|---|
| Web Frontend | Vue 3 | 正式主要使用者介面 |
| Backend | Python Flask | 統一後端入口與系統整合層 |
| AI Agent 主機 | Raspberry Pi 5 | 系統主機與中央控制中心 |
| Database | SQLite | Backend 持久化資料儲存 |
| 固定硬體控制 | ESP32-S3 | 即時硬體控制與安全執行端 |
| 動態新增 Device | ESP-Claw | Edge Runtime 與 Device 擴充環境 |
| ESP-Claw Skill | Lua | Skill 建立與執行語言 |
| AI | OpenAI API | AI Agent 使用的 AI 服務 |
| Mobile App | 暫定 Flutter | 未來規劃；技術【待確認】 |

## 高階系統架構

```mermaid
flowchart TD
    U[使用者] --> W[Web Frontend<br/>Vue 3]
    U -. Future .-> A[Mobile App<br/>未來規劃]

    W --> B[Raspberry Pi 5<br/>Flask Backend + AI Agent]
    A -. Future .-> B

    B --> FC[Fixed Control Channel<br/>固定設備控制通道]
    B --> DC[Dynamic Device Channel<br/>新增設備通道]

    FC --> HC[Hardware Control Interface<br/>介面細節待確認]
    HC --> E[ESP32-S3<br/>固定硬體控制器]

    DC --> EC[ESP-Claw Interface<br/>介面細節待確認]
    EC --> R[ESP-Claw Edge Runtime]
    R --> S[建立與測試 Lua Skill]
    S --> DR[Device Registry<br/>設備註冊]

    E --> HW[GPIO / RMT / UART / I2C]
    DR --> HW

    HW --> D[實體設備與感測器]

    D -->|狀態與感測資料| E
    E -->|執行結果與資料| B
    R -->|新增結果與錯誤| B
    B -->|統一結果| W
```

架構核心原則如下：

- Vue 3 與未來 App 只連接 Flask，不直接連接 ESP32-S3 或呼叫 ESP-Claw。
- Raspberry Pi 5 是系統主要控制中心。
- 已註冊 Device 的日常控制使用 Fixed Control Channel。
- 只有新增、設定或重新建立 Device Capability 時才使用 Dynamic Device Channel。
- 新 Device 完成建立及測試後，必須加入系統 Device 清單；其日常控制改走 Fixed Control Channel。
- ESP-Claw 不介入每一次日常 Device 控制。
- AI Agent 不直接操作 GPIO。

## 系統元件與責任

### Vue 3 Web Frontend

| 負責 | 不負責 |
|---|---|
| Dashboard | 直接操作 GPIO |
| Device 清單與 State 顯示 | 直接連接 ESP32-S3 |
| Fixed Device 控制介面 | 直接呼叫 ESP-Claw |
| 新增 Device 流程 | 直接存取 SQLite |
| AI Chat 介面 | 執行 AI 推理 |
| Automation 設定介面 | 執行排程 |
| History 與錯誤訊息顯示 | — |
| 呼叫 Flask 提供的 API | — |

### Raspberry Pi 5

定位為系統主機與中央控制中心。

| 負責 | 不負責 |
|---|---|
| 執行 Flask Backend 與 AI Agent | 直接產生實體電訊號 |
| 呼叫 OpenAI API | 直接驅動 GPIO、RMT、UART 或 I2C |
| 接收 Vue 3 與未來 App 的請求 | 取代 ESP32-S3 的即時硬體控制 |
| 驗證及轉換使用者操作 | 未經驗證即執行 AI 產生的硬體需求 |
| 判斷使用 Fixed 或 Dynamic Device Channel | — |
| 管理 SQLite、Scheduler 與 Automation 規則 | — |
| 儲存 Device State 與 Execution Log | — |
| 呼叫 ESP32-S3 與 ESP-Claw | — |
| 將結果統一回傳前端 | — |

### Flask Backend

| 負責 | 不負責 |
|---|---|
| 作為 Vue 3、未來 App、AI Agent、SQLite、ESP32-S3 與 ESP-Claw 之間的整合層 | 顯示前端畫面 |
| 提供統一後端介面與驗證輸入 | 直接操作 GPIO |
| 管理錯誤回傳 | 直接建立硬體電路 |
| 呼叫 Fixed Device 控制服務與新增 Device 服務 | — |
| 儲存執行結果 | — |
| 執行 Scheduler 與 Automation 服務 | — |

### AI Agent

AI Agent 執行於 Raspberry Pi 5。

| 負責 | 不負責 |
|---|---|
| 理解使用者自然語言 | 自行繞過安全檢查 |
| 分析環境資料 | 直接控制 GPIO |
| 將意圖轉為結構化 Task | 直接執行任意 Lua 程式 |
| 選擇要控制的 Device 與 Action | 自行決定未授權的硬體腳位 |
| 協助建立 Automation 規則 | 取代硬體安全機制 |
| 決定呼叫 Fixed Device 控制服務或新增 Device 服務 | — |

### ESP32-S3

定位為固定硬體控制器與即時執行端。

| 負責 | 不負責 |
|---|---|
| 執行已註冊 Device 的控制命令 | 高階自然語言理解 |
| GPIO 控制與 RMT 紅外線控制 | 呼叫 OpenAI API |
| Relay、LED、風扇與蜂鳴器控制 | 長期排程管理 |
| DHT22 或 DHT11 感測 | 管理 SQLite |
| LD2410 人體存在偵測 | 顯示 Dashboard |
| 回傳 Device State 與 Sensor 資料 | 複雜 AI 決策 |
| 執行基本硬體安全與離線備援 | — |

### ESP-Claw

ESP-Claw 定位為執行於 ESP32-S3 環境中的 **Edge Runtime**，主要用於 Dynamic Device 擴充。

| 負責 | 不負責 |
|---|---|
| 接收 Raspberry Pi 5 傳來的新增 Device Task | 所有日常 Device 控制 |
| 解析 Device 描述 | Raspberry Pi 5 的 AI 推理 |
| 檢查 Port 與 GPIO 資源及腳位衝突 | Scheduler |
| 選擇適合的 Capability | SQLite |
| 建立或修改 Lua Skill | Web UI |
| 測試新 Device | 未經檢查直接執行任意程式 |
| 管理 Device Registry | — |
| 回傳新增成功或錯誤資訊 | — |

### SQLite

SQLite 執行於 Raspberry Pi 5。

| 負責儲存 | 不負責 |
|---|---|
| Device 基本資料與 State | 執行 Device 控制 |
| Sensor 紀錄 | AI 推理 |
| Automation 規則 | 執行排程 |
| Execution Log | 定義硬體 Port 或 GPIO |
| 新增 Device 紀錄 | — |
| 錯誤紀錄 | — |

SQLite 的實際 Schema、資料表與欄位均為：【待確認】。

## Fixed Control Channel

Fixed Control Channel（固定控制通道）用於已完成註冊的 Device，承擔日常控制與 Sensor 讀取。

### 流程

1. 使用者透過 Vue 3 或未來 App 提出操作。
2. Flask 接收請求，由 Raspberry Pi 5 判斷與驗證。
3. Backend 將結構化 Task 送至 Hardware Control Interface。
4. ESP32-S3 透過 GPIO、RMT、UART 或 I2C 操作實體 Device。
5. 執行結果回傳 Flask，前端據此更新 State。

### 適用功能

- 開啟或關閉冷氣。
- 開關燈與風扇。
- 讀取溫度、濕度與人體存在 State。
- 由 Scheduler 或 Automation 規則觸發 Device。

### 設計目標

- 穩定、快速、低延遲且可預測。
- 每次控制不需重新建立 Skill。
- 每次控制不需呼叫 ESP-Claw。
- Fixed Device 控制命令必須是結構化 Task。

【待確認：固定控制任務格式】

## Dynamic Device Channel

Dynamic Device Channel（動態設備通道）只在新增 Device、設定新 Device 或重新建立 Device Capability 時使用。

### 流程

1. 使用者透過 Vue 3 新增 Device 介面提出需求。
2. Flask 接收需求，由 Raspberry Pi 5 驗證 Device 需求。
3. Backend 透過 ESP-Claw Interface 將 Task 交給 ESP-Claw Edge Runtime。
4. ESP-Claw 執行 Port/GPIO 安全檢查並選擇 Capability。
5. ESP-Claw 建立 Lua Skill 並測試 Device。
6. 測試成功後完成 Device Registry 註冊並回傳結果。
7. Raspberry Pi 5 儲存 Device 資料，前端顯示新增完成。

新增完成後：

- Device 被標記為已註冊並加入系統 Device 清單。
- 日常控制改走 Fixed Control Channel。
- 開關 Device 時不重新產生 Lua Skill。

第一版預計支援的 Dynamic Device Template 包含 Relay、LED、Button、Buzzer、DHT22、LD2410 與 IR Device；最終清單為【待確認】。

Dynamic Device Channel 以可擴充性、安全性、可驗證性與可回復性為重點，不允許任意未受控程式直接操作硬體。

## 資料與控制流程

| 流程 | 輸入 | 處理與路徑 | 輸出 |
|---|---|---|---|
| 手動控制 | 使用者 Device Action | Vue 3 → Flask 驗證 → Fixed Control Channel → ESP32-S3 | 執行結果與更新後 State |
| Sensor 讀取 | 讀取 Task 或定期資料 | ESP32-S3 → Flask → SQLite／Vue 3 | Sensor State 與 History |
| 自然語言控制 | 使用者自然語言 | Vue 3 → Flask → AI Agent → 經驗證的結構化 Task → 適用通道 | 統一結果或錯誤 |
| 新增 Device | Device 描述與設定 | Vue 3 → Flask 驗證 → Dynamic Device Channel → ESP-Claw | 註冊結果或明確錯誤 |
| 排程與 Automation | 時間或條件 | Scheduler／Automation 服務 → 結構化 Task → Fixed Control Channel | Execution Log 與 State |

前端只接收 Backend 統一回傳的結果。介面細節、正式 JSON Task 格式及資料保存結構均【待確認】。

## AI Agent 的位置與責任

AI Agent 位於 Raspberry Pi 5，不放在 ESP32-S3。其責任是判斷「要做什麼」：理解自然語言、分析環境資料、選擇 Device 與 Action，並產生可驗證的結構化 Task。

AI Agent 不負責「腳位怎麼控制」，不得直接操作 GPIO、繞過 Port/GPIO 安全檢查、執行任意 Lua 程式或自行授權硬體腳位。AI 產生的需求必須經 Backend 與對應硬體安全機制驗證後才能執行。

## 排程與自動化的責任

Scheduler 位於 Raspberry Pi 5 的 Flask Backend，負責：

- 固定時間排程與延遲 Task。
- 溫濕度條件與人體存在條件。
- 節能規則。
- 使用者自訂 Automation。

ESP32-S3 本地邏輯只保留：

- 即時硬體反應。
- 緊急停止與硬體保護。
- 網路斷線時的基本備援。
- 必要的短時間倒數。

固定責任原則為：Raspberry Pi 5 負責高階決策與長期排程；ESP32-S3 負責即時執行與硬體安全。

## 硬體安全責任

- 使用者介面只顯示邏輯 Port，不要求一般使用者直接輸入 GPIO。
- 實際 Port 與 GPIO 對應由 Hardware Specification 管理。
- 新增 Device 前必須確認 Port 存在且未被占用。
- 必須確認 GPIO 允許使用，且腳位模式符合 Device 類型。
- Lua Skill 必須通過語法及執行測試。
- 新 Device 測試失敗時不得加入正式 Device 清單。
- 失敗時必須回傳清楚的階段與原因。
- 系統需保留復原或刪除失敗 Device 設定的能力。
- AI Agent 不得繞過任何安全檢查。
- Relay、馬達或高電流 Device 不得由 GPIO 直接供電。

【待確認：Hardware Specification】包含實際 Port、GPIO 白名單與電路細節。

## 現有實作與目標架構的關係

### 目前原型成果

目前已完成的原型功能包含：

- ESP-Claw 環境與 GPIO Skills。
- OpenAI API、Telegram Bot 與自然語言對話。
- ESP32 冷氣紅外線控制，以及 ESP32-S3 透過 RMT 直接發送冷氣紅外線訊號。
- DHT11 溫濕度讀取與 LD2410 人體存在偵測。
- ThingSpeak 上傳與 Bluetooth 控制。
- 基本自動節能邏輯。

### 與目標架構的關係

上述內容代表已驗證的原型成果，不代表最終架構中的所有功能都必須保留相同實作方式：

- Vue 3 與 Flask 將成為正式主要介面與 Backend。
- Telegram Bot 可作為目前測試入口或選配介面。
- ThingSpeak 可作為原型紀錄服務；目標架構的主要資料由 SQLite 管理。
- DHT11 未來可能升級為 DHT22。
- ESP-Claw 已證明可執行 Lua Skill 與 RMT 控制；正式整合方式仍須依目標架構確認。
- 是否保留 Bluetooth 與 ThingSpeak 為【待確認】。

## 架構設計原則

| 原則 | 說明 |
|---|---|
| Separation of Concerns | 各模組責任分離，不跨越安全與控制邊界。 |
| Single Backend Entry | Vue 3 與未來 App 統一連接 Flask。 |
| Dual Channel | Fixed Device 日常控制與 Dynamic Device 新增流程分離。 |
| Safety First | 硬體安全優先於功能執行。 |
| Stable Daily Control | 日常控制不依賴動態生成 Skill。 |
| Controlled Extensibility | Device 擴充必須經 Template、資源檢查與測試。 |
| Traceability | 重要操作、結果與錯誤必須留下紀錄。 |
| Graceful Degradation | AI 失效時仍保留基本手動控制。 |
| Specification First | 先確認規格，再進入開發。 |
| No Hidden Assumptions | 未決定事項一律標示為【待確認】。 |

## 模組責任邊界

| 邊界 | 上游責任 | 下游責任 | 禁止跨越的行為 |
|---|---|---|---|
| Vue 3 ↔ Flask | Vue 3 收集操作並呈現結果 | Flask 驗證、協調與統一回傳 | Vue 3 不直接操作硬體或 SQLite |
| Flask ↔ AI Agent | Flask 提供經整理的請求與資料 | AI Agent 產生可驗證的意圖與 Task | AI Agent 不直接控制 GPIO |
| Flask ↔ ESP32-S3 | Flask 傳送已驗證的 Fixed Device Task | ESP32-S3 即時執行並回傳結果 | Flask 不直接產生硬體電訊號 |
| Flask ↔ ESP-Claw | Flask 驗證新增 Device 需求 | ESP-Claw 檢查、建 Skill、測試與註冊 | ESP-Claw 不承擔所有日常控制 |
| Raspberry Pi 5 ↔ SQLite | Backend 管理資料存取 | SQLite 保存持久化資料 | SQLite 不執行控制或排程 |
| ESP-Claw ↔ Hardware | ESP-Claw 依規格檢查資源 | Hardware 只接受通過檢查的操作 | 不執行未受控程式或未授權腳位操作 |

各介面的正式通訊協定與資料格式均【待確認】。

## 故障與離線處理原則

### ESP32-S3 離線

- Flask 回傳 Device 離線狀態，不得假裝操作成功。
- Backend 記錄失敗結果。
- 前端顯示無法連線。

### ESP-Claw 新增失敗

- 失敗 Device 不得註冊。
- 回傳失敗階段與原因。
- 不影響既有 Fixed Device。
- 允許使用者重新測試或取消。

### Raspberry Pi 5 離線

- Web Backend 與 AI Agent 暫時不可用。
- ESP32-S3 可保留必要的安全邏輯與基本備援。
- 不承諾完整 AI 與 Scheduler 服務。

### OpenAI API 無法使用

- 手動控制仍應可透過 Flask 使用。
- AI Chat 顯示服務暫時不可用。
- 基本 Fixed Device 控制不應受到影響。

## 未來擴充

- Mobile App 為未來規劃，暫定使用 Flutter，最終技術【待確認】。
- 可依相同 Single Backend Entry 原則加入新的使用者介面。
- 可在通過 Template、安全檢查及測試後擴充新的 Dynamic Device 類型。
- Home Assistant 是否整合【待確認】。

未來擴充不得破壞雙通道分工、硬體安全邊界或基本手動控制的可用性。

## 待確認事項

以下事項不得由本文件自行決定：

1. Raspberry Pi 5 與 ESP32-S3 的正式通訊方式。
2. Raspberry Pi 5 與 ESP-Claw 的正式呼叫方式。
3. 正式 API 路徑。
4. JSON Task 格式。
5. SQLite Schema。
6. 實際 Port 與 GPIO 對應。
7. 支援的 Device Template 最終清單。
8. ESP-Claw Skill 儲存與註冊方式。
9. ESP32-S3 離線備援範圍。
10. 身分驗證方式。
11. 是否保留 Telegram Bot。
12. 是否保留 Bluetooth。
13. 是否保留 ThingSpeak。
14. App 是否確定使用 Flutter。
15. Home Assistant 是否整合。
