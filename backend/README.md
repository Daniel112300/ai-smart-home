# Backend

Flask Backend 提供 AI Smart Home Web MVP 的 REST API、Service Layer、MySQL 8 Repository、Mock Device Adapter 與 ESP32 HTTP Device Adapter。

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

## ESP32 HTTP 模式

先執行所有待套用 Migration：

```powershell
python scripts\init_db.py
```

在 `backend/.env` 設定 Environment Default：

```text
DEVICE_ADAPTER_DEFAULT=mock
ESP32_DEFAULT_HOST=YOUR_ESP32_IP
ESP32_DEFAULT_PORT=80
ESP32_REQUEST_TIMEOUT_SECONDS=3
ESP32_ALLOW_SIMULATION_WHEN_OFFLINE=true
APP_TIMEZONE=Asia/Taipei
```

### 舊 ESP32 Gateway 感測整合

Backend 可按需讀取舊 ESP32 Gateway 的 `/health`、`/status` 與 `/sensors`，瀏覽器不會直接連線到 ESP32。實機模式設定如下：

```text
SENSOR_HARDWARE_MODE=esp32
ESP32_GATEWAY_HOST=192.168.1.177
ESP32_GATEWAY_PORT=80
```

請在本機 `.env` 設定實際位址，不要將私人 IP 或 Wi-Fi 憑證提交到 Repository。保留 `SENSOR_HARDWARE_MODE=mock` 即使用明確標示的模擬資料。

每個 Device 可在 MySQL `devices` 保存：

- `adapter_type`：`mock` 或 `esp32_http`
- `controller_host`、`controller_port`
- `control_path_on`、`control_path_off`、`status_path`
- `controller_http_method`：`GET` 或 `POST`
- `timeout_seconds`
- `allow_simulation_when_offline`

設定優先順序為 Database Device Configuration、Environment Default、Safe Mock Fallback。不要把真實 ESP32 IP 寫入程式碼或提交至 Git。

可使用 MySQL Client 將特定 Device 的 `controller_host` 更新為區域網路內的 ESP32 IP；Host 只填 IP 或 Hostname，不含 `http://`。完成後測試：

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/v1/devices/fan/controller-status

$body = @{
    action = "turn_on"
    source = "device_page"
} | ConvertTo-Json

Invoke-RestMethod `
    -Method Post `
    -Uri http://127.0.0.1:5000/api/v1/devices/fan/actions `
    -ContentType "application/json" `
    -Body $body
```

Response 中 `adapter=esp32_http`、`simulated=false`、`controller_status=online` 代表真實 HTTP 控制成功。若離線模擬啟用，會回傳 `simulated=true` 與 `controller_status=offline`。

## 時區

MySQL 與 API 保留 UTC；所有 Timestamp 以包含 `Z` 或 UTC Offset 的 ISO 8601 回傳。Vue Frontend 統一轉為 Asia/Taipei。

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
- ESP32 HTTP Device Adapter：依 Device Configuration 執行 HTTP GET／POST、Health Check、Timeout 與安全錯誤轉換。

不得將真實 `.env`、Wi-Fi Password、私人 ESP32 IP、MySQL Password、Token 或 OpenAI API Secret 提交至 Git。
