# Demo Guide

設定 `DEMO_MODE=true` 後，系統強制使用 Mock Hardware、Mock Speech、Mock AI、Mock Calendar 與 Mock Weather，不需要真實 ESP32 或 OpenAI API Key。

可用 Scenario：`normal`、`high_temperature`、`high_humidity`、`presence`、`away`、`energy_saving`、`budget_risk`、`weather_heat_warning`。

使用 `POST /api/v1/demo/scenarios/{scenario}` 切換情境，再從 Dashboard、Voice Assistant 或 Autonomous Evaluate 展示完整流程。
