# Backend

Flask Backend 提供 AI Smart Home Web MVP 的 REST API、Service Layer、MySQL 8 Repository 與 Mock Repository。

## Windows PowerShell

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### MySQL 8 模式

1. 安裝並啟動 MySQL 8。
2. 編輯 `backend/.env` 的 `DB_HOST`、`DB_PORT`、`DB_NAME`、`DB_USER`、`DB_PASSWORD`。
3. 執行初始化與 Seed：

```powershell
python scripts\init_db.py
$env:USE_MOCK_REPOSITORY = "false"
python run.py
```

### Mock 展示模式

本機 MySQL 暫時不可用時：

```powershell
$env:USE_MOCK_REPOSITORY = "true"
python run.py
```

Mock Repository 使用記憶體資料，重新啟動後會重設。正式設計仍使用 MySQL 8，沒有其他 Database Fallback。

## 驗證

```powershell
python -m compileall app run.py scripts
python -m unittest discover -s tests
```

Health Endpoint：

```text
GET http://127.0.0.1:5000/api/v1/health
```

## Service Boundary

- Route：處理 HTTP 與統一 Response。
- Service：執行 Device、Sensor、Automation、AI Chat 與 Health Use Case。
- Repository：封裝 Mock 或 MySQL 8 Persistence。
- Mock Device Adapter：模擬 ESP32-S3；不代表硬體實際連線。

不得將真實 `.env`、MySQL Password 或 OpenAI API Secret 提交至 Git。
