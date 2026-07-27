# AI Smart Home

AI Smart Home 是以 Raspberry Pi 5 為部署目標，結合 Vue 3、Flask、MySQL 8、ESP32-S3、ESP-Claw 與 AI Agent 的智慧家庭節能控制系統。

目前 Web MVP 可在 Windows 本機啟動，提供 Dashboard、Device、Automation、History、AI Chat、Settings 與 System Status。ESP32-S3、ESP-Claw 與 AI 使用 Mock Service，不代表硬體已實際連線。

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

### 4. 啟動 Vue Frontend

另開一個 PowerShell：

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

瀏覽器開啟 `http://localhost:5173`。

## 詳細說明

- [Backend README](backend/README.md)
- [Frontend README](frontend/README.md)
- [Development Workflow](docs/04_development_workflow.md)
- [Coding Convention](docs/05_coding_convention.md)

## MVP 限制

- ESP32-S3 與 ESP-Claw 尚未實際串接。
- AI Chat 使用 Mock AI，未呼叫 OpenAI API。
- Authentication 與 Notifications 為【待確認】。
- 不包含實際 GPIO、IR Raw Code、雲端部署或正式登入。
