# Frontend

Vue 3 Web Frontend 使用 Vite、Vue Router、Axios 與 Composition API，提供八個可展示頁面並只透過 Flask REST API 存取系統資料。

## Windows PowerShell

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

瀏覽器開啟 `https://localhost:5173`（首次可能需接受自簽憑證）。

`frontend/.env`：

```text
VITE_API_BASE_URL=/api/v1
```

開發時 API 經 Vite HTTPS proxy 轉到 `http://127.0.0.1:5000`，與頁面同源，登入 Cookie 可設 `Secure`。

## Build

```powershell
npm run build
```

Build Artifact 產生於 `frontend/dist/`，不提交至 Git。

## Pages

- Dashboard
- Device
- Automation
- History
- AI Chat
- Settings
- System Status
- Not Found

Frontend 不直接存取 MySQL 8、ESP32-S3 或 ESP-Claw。Backend 未啟動或 API 失敗時，各頁面會顯示 Error State。
