# Repository 結構

## 目錄

- [文件目的](#文件目的)
- [文件範圍](#文件範圍)
- [正式 Repository 結構](#正式-repository-結構)
- [目錄與檔案責任](#目錄與檔案責任)
- [Responsibility Table](#responsibility-table)
- [Responsibility Matrix](#responsibility-matrix)
- [檔案放置原則](#檔案放置原則)
- [Repository Design Principles](#repository-design-principles)
- [待確認事項](#待確認事項)

## 文件目的

本文件定義 AI Smart Home Project Repository 的正式頂層結構、各 Module 的用途、團隊 Owner 與檔案放置原則，作為後續文件與開發工作的共同依據。

## 文件範圍

本文件只規範 Repository 的高階結構與責任分工，不建立程式、不定義 API、不設計 Database Schema，也不決定各 Module 的內部目錄。

## 正式 Repository 結構

```text
ai-smart-home/
│
├── docs/
│
├── frontend/
│
├── backend/
│
├── esp32/
│
├── esp_claw/
│
└── README.md
```

此結構是正式頂層結構。各目錄內部結構須在相關規格確認後建立。

## 目錄與檔案責任

### `docs/`

存放所有正式規格文件，包括 Project、Architecture、Terminology、Repository、Development Workflow 與 Coding Convention 等文件。

### `frontend/`

存放 Vue 3 Web Frontend，涵蓋 Dashboard、Device、History、Automation 與 Chat UI 等前端功能。

### `backend/`

存放 Python Flask Backend、AI Agent、SQLite 與 Scheduler 相關內容。

### `esp32/`

存放 ESP32-S3 Fixed Device 控制相關內容，包括 Relay、IR 與 Sensor 等固定硬體控制。

### `esp_claw/`

存放 ESP-Claw Edge Runtime 相關的 Lua Skill、Capability 與 Device Registry 內容。

### `README.md`

作為 Project 入口，提供 Project 概要、目前狀態與 Documentation Index。

## Responsibility Table

Owner 只使用角色名稱，不使用組員姓名。

| Module | Owner | Description |
|---|---|---|
| `docs/` | System Architect | 維護正式規格、Architecture、跨 Module 規則與整合文件。 |
| `frontend/` | Frontend Developer | 負責 Vue 3 Web Frontend 與使用者介面。 |
| `backend/` | Backend Developer | 負責 Flask、SQLite、AI Agent、Scheduler 與 REST API。 |
| `esp32/` | Hardware Developer | 負責 ESP32-S3 Fixed Device 與硬體控制。 |
| `esp_claw/` | Hardware Developer | 負責 ESP-Claw、Lua Skill、Capability 與 Device Registry。 |
| `README.md` | System Architect | 維護 Project 入口與文件索引。 |
| Cross-module Integration | System Architect | 協調 Module 邊界、規格一致性與整合。 |

## Responsibility Matrix

| Role | 主要責任 |
|---|---|
| System Architect | Architecture、Documentation、API 規格、Database 規格、GitHub、Integration，以及協助 Web。 |
| Frontend Developer | Vue、Dashboard、Device、History、Automation 與 Chat UI。 |
| Backend Developer | Flask、SQLite、AI Agent、Scheduler 與 REST API。 |
| Hardware Developer | ESP32-S3、ESP-Claw、Lua Skill、Relay、IR 與 Sensor。 |

Responsibility Matrix 定義主要 Owner，不代表禁止跨角色協作。跨 Module 修改仍須由相關 Owner Review。

## 檔案放置原則

- 正式規格文件只放置於 `docs/`。
- Vue 3 Web Frontend 內容只放置於 `frontend/`。
- Flask、AI Agent、SQLite 與 Scheduler 內容只放置於 `backend/`。
- ESP32-S3 Fixed Device 控制內容只放置於 `esp32/`。
- ESP-Claw、Lua Skill、Capability 與 Device Registry 內容只放置於 `esp_claw/`。
- `README.md` 只作為 Project 入口，不取代 `docs/` 內的正式規格。
- 跨 Module 的介面或責任變更，必須先更新相關規格並經 Review。
- 未經確認不得自行新增新的頂層目錄。

## Repository Design Principles

| Principle | 說明 |
|---|---|
| Separation of Modules | 依 Frontend、Backend、固定硬體、動態 Device 擴充與 Documentation 分離內容。 |
| Documentation First | 重要決策與共用認知先記錄於正式文件。 |
| Specification First | API、Database、Hardware 與整合行為先確認規格，再開始實作。 |
| Single Responsibility | 每個目錄與 Module 只承擔其明確定義的主要責任。 |
| Easy Integration | 以清楚邊界、統一命名與可追蹤變更降低整合成本。 |

## 待確認事項

- App 是否使用 Flutter。
- 正式 API 規格。
- Database Schema。
- Hardware Port Mapping。
- Device Template 最終清單。
- Security 規格。
- Authentication 方式。
- Cloud Deployment 規劃。
- 各 Module 的內部目錄結構。

以上事項不得由本文件自行決定。
