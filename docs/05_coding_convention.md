# Coding Convention

## 目錄

- [文件目的](#文件目的)
- [文件範圍](#文件範圍)
- [General](#general)
- [Python](#python)
- [Vue](#vue)
- [JSON](#json)
- [Device 命名](#device-命名)
- [API](#api)
- [Folder](#folder)
- [Markdown](#markdown)
- [命名檢查表](#命名檢查表)
- [待確認事項](#待確認事項)

## 文件目的

本文件定義 AI Smart Home Project 的程式碼、資料格式、Device ID、API URL、Folder 與 Markdown 命名及格式規則，確保四位組員產出的內容一致且容易整合。

## 文件範圍

本文件只規範 Coding Convention，不建立程式、API 路徑或 Database Schema。Framework 的進階規則、工具設定與尚未列出的語言規範均【待確認】。

## General

所有程式與文字檔案統一使用：

| 項目 | 規則 |
|---|---|
| Character Encoding | UTF-8 |
| Line Ending | LF |
| Indentation | 4 spaces |

通用規則：

- 不使用 Tab 作為縮排。
- 同一識別名稱在 Frontend、Backend、Hardware、JSON 與 Documentation 中應保持語意一致。
- Project 名詞統一依 `docs/01_terminology.md` 使用 Device、Action、Device ID 與 Task，不使用 Equipment、Object、Target 或 Control Object 取代。
- 未確認的命名與格式不得自行新增規則，應標示為【待確認】。

## Python

| 項目 | 規則 | 範例 |
|---|---|---|
| Variable | `snake_case` | `device_state` |
| Function | `snake_case` | `get_device_state` |
| Module | `snake_case` | `device_service.py` |
| Class | `PascalCase` | `DeviceService` |

其他 Python Coding Style 與工具設定【待確認】。

## Vue

| 項目 | 規則 | 範例 |
|---|---|---|
| Component | `PascalCase` | `DeviceCard` |
| Component File | `PascalCase` | `DeviceCard.vue` |
| Variable | `camelCase` | `deviceState` |
| Function | `camelCase` | `loadDeviceState` |

Vue 內部結構、其他檔案類型與工具設定【待確認】。

## JSON

所有 JSON Key 統一使用 `snake_case`。

正確範例：

```json
{
    "device_id": "living_room_ac",
    "action": "【待確認】",
    "sensor_value": "【待確認】",
    "created_at": "【待確認】"
}
```

不得混用下列格式：

- `deviceId`
- `DeviceID`

範例只示範命名方式，不代表正式 JSON Task 格式、欄位、資料型別或 API Contract。

## Device 命名

Device ID 統一使用：

- 英文字母小寫。
- 多個單字以底線 `_` 分隔。
- 名稱需清楚表達 Device 的位置或用途。

正確範例：

- `living_room_ac`
- `desk_lamp`
- `bedroom_fan`

Device ID 的唯一性範圍、長度限制與產生方式【待確認】。

## API

API URL 全部使用英文小寫，不使用 CamelCase。

本文件不建立或示範實際 API 路徑。URL 單字分隔方式、Versioning 與其他 API Naming Rules【待確認】。

## Folder

- Folder Name 全部使用英文。
- Folder Name 不得使用中文。
- 已確認的頂層 Folder Name 依 `docs/03_repository_structure.md`。
- 新增 Folder 前需確認其 Module 與 Single Responsibility。

未由正式 Repository 結構定義的 Folder Naming Style【待確認】。

## Markdown

Markdown Filename 統一使用：

- 英文小寫。
- 多個單字以底線 `_` 分隔。
- File Extension 使用 `.md`。

正確範例：

- `system_architecture.md`
- `api_spec.md`

Markdown 應使用清楚的 Heading、List 與 Table；正式規格文件存放於 `docs/`。

## 命名檢查表

| 對象 | 命名規則 |
|---|---|
| Python Variable／Function／Module | `snake_case` |
| Python Class | `PascalCase` |
| Vue Component／Component File | `PascalCase` |
| Vue Variable／Function | `camelCase` |
| JSON Key | `snake_case` |
| Device ID | 英文小寫與底線 |
| API URL | 英文小寫，不使用 CamelCase |
| Folder | 英文，不使用中文 |
| Markdown Filename | 英文小寫、底線與 `.md` |

## 待確認事項

- Python 進階 Coding Style 與檢查工具。
- Vue 內部結構與其他檔案命名。
- API URL 單字分隔方式與 Versioning。
- Device ID 唯一性、長度與產生規則。
- Folder Naming Style。
- 測試檔案命名。
- Hardware、ESP32-S3 與 Lua 的詳細 Coding Convention。
- 格式檢查與自動化工具。

以上事項不得由本文件自行決定。
