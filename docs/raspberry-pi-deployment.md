# Raspberry Pi 5 Deployment

1. 將 Repository 放置於 `/opt/ai-smart-home`。
2. 依 `deploy/raspberry-pi/backend.env.example` 建立 `/etc/ai-smart-home/backend.env`。
3. 執行 `backend/.venv/bin/python backend/scripts/init_db.py`。
4. 以 root 執行 `deploy/raspberry-pi/install.sh`。
5. 啟用 Backend、Scheduler 與 Nginx。

```text
systemctl status ai-smart-home-backend
systemctl restart ai-smart-home-backend
journalctl -u ai-smart-home-backend
curl http://127.0.0.1:5000/api/v1/system/health
```

系統服務以低權限 `ai-smart-home` 使用者執行；環境檔權限應限制為該使用者與管理者可讀。
