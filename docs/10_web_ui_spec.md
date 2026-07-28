# Vue 3 Web UI Specification

## 1. 文件目的與範圍

本文件定義 AI Smart Home Web Frontend 的資訊架構、Page、Navigation、Responsive Design、UI Flow、Page Responsibility 與 REST API Mapping。內容為 Vue 3 介面規格，不包含 Vue Component 或其他實作程式碼。

## 2. UI 原則

- Single Backend Entry：Web Frontend 只呼叫 Flask REST API。
- Safety First：危險或不可逆 Action 必須清楚提示並要求確認。
- State Clarity：明確區分 Online、Offline、Loading、Unknown、Success 與 Failure。
- No False Success：只有 Backend 回報成功才能顯示操作成功。
- Consistent Terminology：統一使用 Device、Action、Device ID、Task、State 與 Automation。
- Progressive Disclosure：一般使用者只看 Logical Port，不輸入實際 GPIO。
- Responsive First：Desktop、Tablet 與 Mobile Browser 都可完成主要流程。
- Accessible Feedback：重要狀態不可只以顏色區分，需搭配文字或 Icon。

## 3. Information Architecture

```mermaid
flowchart TD
    ROOT[AI Smart Home] --> DASH[Dashboard]
    ROOT --> DEV[Device]
    DEV --> DETAIL[Device Detail]
    DEV --> ADD[Add Device]
    ROOT --> AUTO[Automation]
    AUTO --> EDIT[Automation Editor]
    ROOT --> HIST[History]
    ROOT --> CHAT[AI Chat]
    ROOT --> SET[Settings]
```

## 4. Global Layout 與 Navigation

### 4.1 Desktop／Tablet

- Header：Project 名稱、System Status、Page Title、全域錯誤提示入口。
- Sidebar：Dashboard、Device、Automation、History、AI Chat、Settings。
- Main Content：目前 Page 內容。
- Feedback Layer：Toast、Dialog、Loading、Offline Banner。

### 4.2 Mobile Browser

- Header 保留 Page Title 與 System Status。
- Navigation 使用可收合選單或 Bottom Navigation；最終形式【待確認】。
- Table 應轉為 Card、橫向捲動或精簡欄位，不允許主要 Action 無法操作。

### 4.3 Navigation Rules

- Dashboard 為預設登入後 Page；Authentication 流程【待確認】。
- Device Detail、Automation Editor 與 Registration Progress 可由 URL 直接定位。
- 離開有未儲存資料的表單前須提示。
- Browser Back 應回到合理的 List／來源 Page，不重複提交 Action。

## 5. Page Responsibility Summary

| Page | 主要責任 | 不負責 |
|---|---|---|
| Dashboard | 顯示 System、Device、Sensor、Automation 與錯誤摘要 | 完整 History 分析、硬體設定 |
| Device | Device List、State、Filter、進入 Detail 與 Add Device | 直接連接 ESP32-S3／ESP-Claw |
| Device Detail | 顯示 Capability、Current State、Action 與近期紀錄 | 提供不受支援的 Action |
| Add Device | 收集 Template、Device ID、Logical Port 與設定；呈現測試階段 | 要求一般使用者輸入 GPIO |
| Automation | List、建立、編輯、啟停與刪除 Automation | 直接執行 GPIO |
| History | 查詢 Sensor、Device State、Task 與 Execution Log | 修改歷史資料 |
| AI Chat | 自然語言互動、顯示建議或待確認 Task | 繞過 Backend 與安全確認 |
| Settings | 顯示可公開系統設定、服務狀態與允許修改項目 | 顯示 Secret、直接改 Hardware Mapping |

## 6. Dashboard

### 6.1 Content

- System Status：Backend、MySQL 8、ESP32-S3、ESP-Claw 與 AI 服務。
- Device Summary：總數、Online、Offline、Unknown 與 Failed Registration。
- Sensor Summary：最新 Temperature、Humidity 與 Presence State。
- Active Automation：已啟用數量與近期觸發結果。
- Recent Activity：近期 Task 與錯誤。
- Quick Navigation：前往 Device、Add Device、Automation、History 與 AI Chat。

### 6.2 States

- Loading 使用 Skeleton 或明確 Loading Indicator。
- 部分服務失效時顯示 Partial Data，不隱藏其他可用功能。
- AI 服務失效不影響 Fixed Device 手動控制入口。

## 7. Device Page

### 7.1 Device List

顯示 Device Name、Device ID、Type、Connection Status、Registration Status、摘要 State 與 Updated Time。支援文字搜尋、Status／Type Filter、Pagination 與前往 Device Detail。

### 7.2 Device Detail

- Basic Information：Name、Device ID、Type、Connection、Registration。
- Current State：以 Capability 適合的元件顯示。
- Action Panel：只顯示 Backend 回傳的支援 Action。
- Recent History：近期 State 與 Execution Log 摘要。
- Offline 時停用不可安全執行的 Action，並說明原因。

### 7.3 Add Device Flow

```mermaid
flowchart LR
    A[選擇 Device Template] --> B[輸入 Device ID 與 Name]
    B --> C[選擇 Logical Port]
    C --> D[填寫 Template 設定]
    D --> E[確認摘要]
    E --> F[建立 Registration]
    F --> G[安全檢查]
    G --> H[Skill 建立與測試]
    H -->|Success| I[完成註冊]
    H -->|Failure| J[顯示階段與原因]
    J --> K[重新測試或取消]
```

- UI 不顯示或提交實際 GPIO。
- Registration Progress 顯示 `pending`、檢查、Skill、測試、完成或失敗階段。
- 失敗 Device 不得出現在正式 Device List；可重新測試或取消。

## 8. Automation Page

### 8.1 List

顯示 Name、Trigger Type、Device、Enabled、Next Run 與 Last Result；支援搜尋、Filter、啟停、編輯與刪除。

### 8.2 Editor

1. 輸入 Automation Name。
2. 選擇 Trigger：Schedule、Temperature、Humidity、Presence 或支援類型。
3. 設定 Condition。
4. 選擇已註冊 Device 與其支援 Action。
5. 檢查摘要與衝突。
6. 儲存並顯示結果。

刪除與可能造成立即 Device 變更的設定需 Confirmation。Trigger 與 Condition 的最終允許規則由 Backend 驗證。

## 9. History Page

### 9.1 Views

- Device State History。
- Sensor Reading History。
- Task History。
- Execution Log。

### 9.2 Filter 與呈現

支援 Device、Status、Metric、Start Time、End Time 與 Pagination。數值 Sensor 可用 Chart 與 Table；Presence、Task 與 Error 使用 Timeline 或 Table。所有項目顯示 Timestamp，UI 轉換為使用者時區。

History 只供查詢，不提供修改或刪除操作；Export 功能【待確認】。

## 10. AI Chat Page

- Conversation List 與目前 Conversation。
- Message Input、Sending、Waiting、Error 與 Retry State。
- AI 回答需區分一般說明、建議與可執行 Task。
- 可執行 Task 顯示 Device、Action、Parameters 與影響摘要；需要確認的操作在送出前要求使用者確認。
- AI Agent 不得直接控制 GPIO 或呼叫 ESP-Claw；所有 Task 經 Flask 驗證。
- AI 服務不可用時顯示明確訊息，並提供前往 Device Page 的手動控制入口。

Message Streaming、Conversation Retention 與刪除功能【待確認】。

## 11. Settings Page

### 11.1 Sections

- System Status：Backend、MySQL 8、ESP32-S3、ESP-Claw、AI Service。
- General：允許使用者修改的顯示或系統偏好【待確認】。
- Device Environment：只讀 Logical Port Summary；Hardware Mapping 不可由一般 UI 修改。
- About：Project Version、Documentation Link 與 Build Information。

### 11.2 Security Boundary

- 不顯示 OpenAI API Secret、Database Credential 或內部 Hardware Credential。
- Authentication 與可修改 Settings 的權限【待確認】。
- 敏感變更須重新確認，並由 Backend 驗證。

## 12. API Mapping

| UI Page／Flow | Method | API Path | 用途 |
|---|---|---|---|
| Dashboard | GET | `/api/v1/dashboard` | 摘要資料 |
| Dashboard／Settings | GET | `/api/v1/system-status` | 服務狀態 |
| Device List | GET | `/api/v1/devices` | Device 查詢 |
| Device Detail | GET | `/api/v1/devices/{device_id}` | Device 資訊 |
| Device Detail | GET | `/api/v1/devices/{device_id}/state` | Current State |
| Device Detail | GET | `/api/v1/devices/{device_id}/capabilities` | 支援 Capability |
| Device Action | POST | `/api/v1/devices/{device_id}/actions` | 建立 Action Task |
| Add Device | GET | `/api/v1/device-templates` | Template 選項 |
| Add Device | GET | `/api/v1/ports` | Logical Port 選項 |
| Add Device | POST | `/api/v1/device-registrations` | 建立 Registration |
| Registration Progress | GET | `/api/v1/device-registrations/{registration_id}` | 查詢階段 |
| Registration Retry | POST | `/api/v1/device-registrations/{registration_id}/test` | 重新測試 |
| Automation | GET／POST | `/api/v1/automations` | List／建立 |
| Automation Detail | GET／PUT／DELETE | `/api/v1/automations/{automation_id}` | 查詢／更新／刪除 |
| Automation State | PATCH | `/api/v1/automations/{automation_id}/state` | 啟用／停用 |
| History | GET | `/api/v1/history/device-states` | State History |
| History | GET | `/api/v1/history/sensor-readings` | Sensor History |
| History | GET | `/api/v1/execution-logs` | Execution Log |
| AI Chat | POST | `/api/v1/ai/messages` | AI Message |
| Settings | GET／PATCH | `/api/v1/settings` | 允許的設定 |

Web UI 不得使用未列於 `07_api_spec.md` 的 Path；API Contract 變更須同步更新兩份文件。

## 13. UI State 與 Error Handling

| State | UI 行為 |
|---|---|
| Loading | 顯示 Loading，不重複提交 |
| Empty | 說明目前無資料並提供合理下一步 |
| Validation Error | 在對應 Field 顯示可修正訊息 |
| Offline | 顯示 Device／Service 離線，停用不安全 Action |
| Conflict | 顯示 Port、Device ID 或 Automation 衝突 |
| Accepted Task | 顯示 Pending／Running 並查詢最終結果 |
| Success | 顯示已由 Backend 確認的結果並更新 State |
| Failure | 顯示 Error Code 對應訊息、Request ID 與可行下一步 |

錯誤訊息不得顯示 Stack Trace、Credential 或內部路徑。

## 14. Responsive Design

| Breakpoint 類型 | Layout 行為 |
|---|---|
| Desktop | 固定 Sidebar、多欄 Dashboard、完整 Table |
| Tablet | 可收合 Sidebar、雙欄或單欄 Content |
| Mobile | 單欄、觸控友善 Action、Card／精簡 Table |

實際 Pixel Breakpoint【待確認】。主要 Action 的觸控區域、Dialog、Chart 與 Form 必須在小螢幕可操作；不得只依 Hover 提供必要功能。

## 15. Accessibility 與一致性

- Form Control 具 Label、Required、Error 與 Keyboard Focus。
- Status 同時使用文字／Icon，不只使用顏色。
- Dialog 可由 Keyboard 操作並管理 Focus。
- Heading 層級、Button Label、Date／Time 與 Terminology 全站一致。
- Color Contrast、ARIA 與 Accessibility 驗收標準【待確認】。

## 16. 待確認事項

- Authentication UI 與權限角色。
- Mobile Navigation 最終形式與 Pixel Breakpoint。
- Design Token、Color、Typography 與 Icon System。
- AI Message Streaming 與 Conversation Retention。
- History Export。
- Settings 可修改範圍。
- App 與 Web 的 UI 共用策略。
## Device Provisioning Wizard 實作同步

Device Page 提供五步驟 Wizard：

1. 選擇 Device Type。
2. 選擇一個或多個 Capability。
3. 選擇相容且 `available` 的 PORT A–D；不顯示 GPIO。
4. 輸入名稱、位置、圖示／類型圖與備註。
5. 顯示 Port 驗證、Mock Skill reference、模擬測試與 Registry 啟用進度。

畫面固定標示「目前使用模擬 ESP-Claw 測試」。失敗時顯示 Backend 原因，支援重新測試、返回修改 Port與取消新增；成功後立即重新載入 Device Registry。只有 `active` Device 的 Fixed Control Action 可操作，日常控制仍使用 `/api/v1/devices/{device_id}/actions`。
## 即時環境狀態與 Sensor History

Dashboard 使用 `/api/v1/environment/latest`，集中顯示 Temperature、Humidity、Presence、Last Updated、Health 與 Mock／ESP32 Source。更新間隔由 `VITE_SENSOR_REFRESH_INTERVAL_MS` 控制；離開 Page 時停止 Timer，前一次 Request 未完成時不重送，並提供手動 Refresh。

History 的 Sensor 模式支援 Sensor Key、Capability、Quality、Source、Controller 與日期範圍，時間統一轉為 Asia/Taipei。System Status 顯示 Sensor Hub Mode、Controller Status、Last Seen、Response Time、Firmware、RSSI、Free Heap、Sensor／Stale／Invalid 數量。

無資料顯示「尚未收到感測資料」；Mock 模式固定標示 Mock Sensor Data，不得呈現為真實 ESP32 Online。
## Automation Engine UI

Automation Page 提供 Rule 列表、Enabled 狀態、Trigger、Condition、Action、Last Triggered、Next Run、Engine Status，以及編輯、測試、立即執行與刪除操作。

建立／編輯使用五步驟 Wizard：基本資料、Trigger／Condition、排程與 cooldown、Active Registry Device／Action、確認。使用者只能選擇結構化欄位，不可輸入 SQL、Python、GPIO 或任意 URL。

Dashboard 顯示 Active Automation Count、Engine Status 與 Last Evaluation；History 提供 Automation Execution 篩選；System Status 顯示 Scheduler、最近成功／失敗、Active Rule 與 Running Execution。
## AI Decision Workspace

Dashboard 顯示 Current Recommendation、Comfort Score、Energy Status、Confidence 與更新時間。

AI Workspace 顯示 Current Context、Recommendation、Confidence、Explanation 與 Decision Timeline，並明確標示 Mock Provider。Recommendation 不代表 Device 已執行；需顯示 `not_executed` 安全說明。
