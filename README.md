# AI Smart Home

## Runtime Integration

Web MVP 支援可切換的 AI、Calendar、Weather、Speech 與 Hardware Provider，並提供 Text、Voice 與 Autonomous 三種 AI 輸入模式。預設 Hardware、Speech 與 AI 使用 Mock；Autonomous AI 預設停用且為 `suggest_only`。

- [Final Architecture](docs/final-architecture.md)
- [ESP32 Hardware API](docs/esp32-hardware-api.md)
- [Voice Flow](docs/voice-flow.md)
- [Autonomous AI](docs/autonomous-ai.md)
- [Raspberry Pi Deployment](docs/raspberry-pi-deployment.md)
- [Demo Guide](docs/demo-guide.md)

AI Smart Home 是以 Raspberry Pi 5 為部署目標，結合 Vue 3、Flask、MySQL 8、ESP32-S3、ESP-Claw 與 AI Agent 的智慧家庭節能控制系統。

目前 Web MVP 可在 Windows 本機啟動，提供 Dashboard、Device、Automation、History、AI Chat、Settings 與 System Status。Fixed Device 可依設定使用 Mock Adapter 或 ESP32 HTTP Adapter；ESP-Claw 與 AI 尚未實際串接。

## Technology Stack

- Frontend：Vue 3、Vite、Vue Router、Axios、Composition API
- Backend：Python Flask、Flask-CORS
- Database：MySQL 8
- Server：Raspberry Pi 5（最終部署目標）
- Edge Device：ESP32-S3
- Dynamic Device Runtime：ESP-Claw
- Version Control：GitHub

## Project Structure

```text
ai-smart-home/
├── backend/
├── docs/
├── frontend/
├── CONTRIBUTING.md
├── FILE_GUIDE.md
└── README.md
```

正式規格請依序閱讀 [CONTRIBUTING.md](CONTRIBUTING.md)、[FILE_GUIDE.md](FILE_GUIDE.md) 與 `docs/00` 至 `docs/10`。

## Windows PowerShell 快速啟動

### 1. 安裝必要軟體

安裝 Node.js、Python 3 與 MySQL 8，並啟動 MySQL 服務。

### 2. 建立 MySQL Database 與 Seed Data

```powershell
cd backend
Copy-Item .env.example .env
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts\init_db.py
```

請先依本機 MySQL Account 修改 `backend/.env`。初始化腳本會建立 `ai_smart_home` Database、Schema 與 Seed Data。

### 3. 啟動 Flask Backend

正式 MySQL 模式：

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
$env:USE_MOCK_REPOSITORY = "false"
python run.py
```

若本機尚未建立 MySQL，可使用展示模式：

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
$env:USE_MOCK_REPOSITORY = "true"
python run.py
```

Backend 預設網址為 `http://127.0.0.1:5000`，Health Endpoint 為 `http://127.0.0.1:5000/api/v1/health`。

### 4. 設定 ESP32 HTTP Adapter

`backend/.env` 可提供安全預設值：

```text
DEVICE_ADAPTER_DEFAULT=mock
ESP32_DEFAULT_HOST=YOUR_ESP32_IP
ESP32_DEFAULT_PORT=80
ESP32_REQUEST_TIMEOUT_SECONDS=3
ESP32_ALLOW_SIMULATION_WHEN_OFFLINE=true
APP_TIMEZONE=Asia/Taipei
```

Device 的 Database Configuration 優先於 Environment Default。`fan` 與 `air_conditioner` Seed 使用 `esp32_http`，控制路徑分別為 `/fan/on`、`/fan/off`、`/ac/on`、`/ac/off`，Status Path 為 `/health`。

若 ESP32 離線且 `allow_simulation_when_offline` 為 `true`，系統會使用 Mock Fallback 並明確回傳 `simulated: true`；若為 `false`，則回傳 Controller Error，不更新 Device State。

Controller Status：

```text
GET http://127.0.0.1:5000/api/v1/devices/fan/controller-status
GET http://127.0.0.1:5000/api/v1/system-status
```

### 5. 啟動 Vue Frontend

另開一個 PowerShell：

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

瀏覽器開啟 `https://localhost:5173`（開發伺服器為 HTTPS；首次可能需接受自簽憑證）。

## 詳細說明

- [Backend README](backend/README.md)
- [Frontend README](frontend/README.md)
- [Development Workflow](docs/04_development_workflow.md)
- [Coding Convention](docs/05_coding_convention.md)

## MVP 限制

- ESP32-S3 只完成可配置 HTTP Adapter；未修改 Firmware、GPIO 或 IR Raw Code。
- ESP-Claw 尚未實際串接。
- AI Chat 使用 Mock AI，未呼叫 OpenAI API。
- Authentication 與 Notifications 為【待確認】。
- 不包含實際 GPIO、IR Raw Code、雲端部署或正式登入。

## Device Registry 與新增設備

Web MVP 現在提供 Device Registry、Capability、Port Registry 與五步驟新增設備 Wizard。新增設備使用獨立 Dynamic Device Channel：

```text
Vue → Flask → DeviceProvisioningService → Port Registry
→ MockEspClawClient → Connection Test → Device Registry
```

`ESP_CLAW_MODE=mock` 只會建立模擬 `skill_reference` 與測試結果，不會產生 Lua、修改 ESP32 Firmware 或連接真實 ESP-Claw。通過測試並啟用後，Device 才會轉為 `active`，日常控制改走既有 Fixed Control Channel，不再呼叫 ESP-Claw。

一般使用者只選擇 PORT A、PORT B、PORT C 或 PORT D。Migration 005 內的 GPIO 是開發示例 mapping，均標記 `requires_hardware_confirmation`；保留 GPIO 清單與實際板端腳位必須由 Hardware Developer 依最終 ESP32-S3 板子確認。

## Sensor Telemetry Pipeline

Sensor 資料統一經過 Flask，不允許 Web、Automation 或未來 AI 直接讀取 ESP32：

```text
ESP32 Hardware API → SensorService → Repository → MySQL 8
→ Dashboard／History／Automation Context
```

支援兩種輸入：

- Poll：`POST /api/v1/sensors/poll`，Backend 透過固定 `GET /status` 與 `GET /sensors` Contract 取得資料。
- Push：`POST /api/v1/sensors/ingest`，ESP32 將同一標準 payload 傳入 Flask。

目前實機執行設定使用 `SENSOR_HARDWARE_MODE=esp32`。舊 ESP32 Gateway 實機模式使用 `ESP32_GATEWAY_HOST` 與 `ESP32_GATEWAY_PORT`，由 Flask 按需讀取 `/health`、`/status`、`/sensors` 並轉換為統一 Sensor 格式；ESP32 離線或讀值無效時不會讓 Backend 當機，也不會以 `0` 代替無效溫濕度。測試環境仍可明確設定 `SENSOR_HARDWARE_MODE=mock`。

Telemetry 在 MySQL 與 API 使用 UTC；Web 轉為 Asia/Taipei。Temperature、Humidity 與 Presence 會經 Registry、型別、單位、範圍、Quality、重複與 Stale／Offline 驗證。

## 時間與敏感設定

- MySQL 8 與 API Timestamp 使用 UTC ISO 8601。
- Web Frontend 統一顯示 Asia/Taipei，格式為 `YYYY/MM/DD HH:mm:ss`。
- 不覆寫既有 Database Timestamp。
- 不得提交真實 `.env`、Wi-Fi Password、API Key、Token、MySQL Password 或私人 ESP32 IP。
## Automation Engine

Automation Engine 位於 Flask Backend，資料流固定為：

```text
SensorService → AutomationEngine → DeviceControlService
→ Device Adapter → ESP32 Hardware API → Hardware
```

Rule 支援 `sensor_change`、`schedule`、`interval`、`manual` Trigger，以及白名單 Condition Operator。所有 Device Action 均透過 `DeviceControlService` 並以 `source=automation` 寫入 `control_history`；Automation 不直接操作 GPIO、ESP32、ESP-Claw、Device State 或 Sensor Table。

排程器使用 APScheduler，Evaluation 與 Schedule Job 均限制單一執行實例。Seed Rule 預設停用且標示 `development_seed=true`，需由組員確認 Device 與門檻後才可啟用。
## AI Decision Engine

AI Decision Engine 使用本機 deterministic Mock 分析，整合 Environment、Budget、Energy、Weather、Calendar、Presence、Comfort、Device、Automation 與 Memory Context。

目前 AI、Calendar、Weather 與 Speech Provider 全部為 Mock，不使用 OpenAI SDK、Google API、OAuth、外部 Weather API 或 API Key。Decision Engine 僅提供 Recommendation、Confidence、Explanation 與 Suggested Tool，不會自行控制 Device。
