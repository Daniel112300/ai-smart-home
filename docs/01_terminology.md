# Terminology Glossary

## Table of Contents

- [Purpose](#purpose)
- [Scope](#scope)
- [Naming Rules](#naming-rules)
- [Project](#project)
- [AI Smart Home](#ai-smart-home)
- [AI Agent](#ai-agent)
- [Web Frontend](#web-frontend)
- [Vue 3](#vue-3)
- [Backend](#backend)
- [Flask](#flask)
- [Raspberry Pi](#raspberry-pi)
- [ESP32-S3](#esp32-s3)
- [ESP-Claw](#esp-claw)
- [Lua](#lua)
- [Skill](#skill)
- [Capability](#capability)
- [Device](#device)
- [Fixed Device](#fixed-device)
- [Dynamic Device](#dynamic-device)
- [Device Registry](#device-registry)
- [Port](#port)
- [GPIO](#gpio)
- [Relay](#relay)
- [IR Device](#ir-device)
- [Temperature Sensor](#temperature-sensor)
- [Humidity Sensor](#humidity-sensor)
- [Presence Sensor](#presence-sensor)
- [Fixed Control Channel](#fixed-control-channel)
- [Dynamic Device Channel](#dynamic-device-channel)
- [Task](#task)
- [Action](#action)
- [State](#state)
- [Device ID](#device-id)
- [Automation](#automation)
- [Scheduler](#scheduler)
- [Execution Log](#execution-log)
- [Dashboard](#dashboard)
- [History](#history)
- [SQLite](#sqlite)
- [REST API](#rest-api)
- [JSON](#json)

## Purpose

本文件定義 AI Smart Home 專案的共同名詞。後續 Web Frontend、Backend、ESP32-S3、ESP-Claw、REST API、Database、GitHub Issue 與專案文件皆必須使用本文件中的名稱。

## Scope

本文件涵蓋目前已指定的專案、系統元件、Device、控制通道、執行流程、資料與介面相關名詞。本文件只統一詞彙，不設計 REST API、Database Schema 或實作細節。

## Naming Rules

- 統一使用 `Device`，不使用 Equipment、Object、Target 或 Control Object 指稱設備。
- 統一使用 `Action` 指稱可對 Device 執行的操作。
- 統一使用 `Device ID` 指稱 Device 的識別碼。
- 統一使用 `Task` 指稱系統需要執行的一項工作。
- 除本文件定義的名稱外，其他名稱皆須先確認並更新本文件後才能使用。

# Project

## 中文名稱

專案

## 定義

為達成特定目標而進行的整體規劃、設計、開發、驗證與文件工作。

## 在本專案中的責任

涵蓋 AI Smart Home 的系統規格、軟體、Edge Device、文件與團隊協作成果。

## 不負責的內容

不指稱任何單一系統元件、Device、Task 或 Action。

## 備註（若有）

本 Repository 視為正式 Project Repository，不是 Demo。

# AI Smart Home

## 中文名稱

AI 智慧家庭系統

## 定義

本 Project 建立的 AI Agent-based Smart Home System，讓使用者透過 Web 控制家中 Device，並由 AI 協助控制、Automation 與節能。

## 在本專案中的責任

整合 Web Frontend、Backend、Edge Device、ESP-Claw、Device 與兩條控制通道。

## 不負責的內容

不指稱單一 AI Agent、單一 Device 或單一控制通道。

## 備註（若有）

App 屬於未來規劃；具體規格【待確認】。

# AI Agent

## 中文名稱

AI 代理

## 定義

位於 Backend、用於理解使用者自然語言並協助產生系統可執行意圖的 AI 元件。

## 在本專案中的責任

協助理解自然語言，以及協助 Device 控制、Automation 與節能相關處理。

## 不負責的內容

不直接操作 GPIO、Relay 或 IR Device，也不取代 Fixed Control Channel 與 Dynamic Device Channel。

## 備註（若有）

AI Agent 的決策邊界、確認機制與失敗處理【待確認】。

# Web Frontend

## 中文名稱

Web 前端

## 定義

使用者透過瀏覽器操作 AI Smart Home 的介面。

## 在本專案中的責任

呈現 Dashboard、Device State、History 等資訊，並將使用者的控制或新增 Device 請求送至 Backend。

## 不負責的內容

不直接控制 ESP32-S3、ESP-Claw 或實體 Device，不執行 AI 推理、Scheduler 或 Database 存取。

## 備註（若有）

Web Frontend 使用 Vue 3。

# Vue 3

## 中文名稱

Vue 3 前端框架

## 定義

本 Project 用於建立 Web Frontend 的前端框架。

## 在本專案中的責任

支援 Web Frontend 的介面與使用者互動實作。

## 不負責的內容

不負責 Backend、AI Agent、Database、Scheduler 或 Edge Device 控制。

## 備註（若有）

具體套件與專案結構【待確認】。

# Backend

## 中文名稱

後端

## 定義

AI Smart Home 的伺服器端系統。

## 在本專案中的責任

負責 REST API、AI Agent、SQLite、Scheduler、OpenAI 整合，以及協調 Fixed Control Channel 與 Dynamic Device Channel。

## 不負責的內容

不呈現 Web Frontend，不直接驅動 GPIO、Relay、IR Device 或 Sensor。

## 備註（若有）

Backend 使用 Python Flask。

# Flask

## 中文名稱

Flask 後端框架

## 定義

本 Project 用於建立 Backend 的 Python Web Framework。

## 在本專案中的責任

承載 Backend 的 REST API 與相關伺服器端處理。

## 不負責的內容

不負責 Web Frontend 呈現、實體 Device 驅動或 Lua Skill 執行。

## 備註（若有）

Backend 的模組結構【待確認】。

# Raspberry Pi

## 中文名稱

樹莓派

## 定義

本 Project 中預計使用的運算平台。

## 在本專案中的責任

【待確認】

## 不負責的內容

【待確認】

## 備註（若有）

部署位置、連接方式與實際職責【待確認】。

# ESP32-S3

## 中文名稱

ESP32-S3 邊緣裝置

## 定義

位於 Fixed Control Channel 的 Edge Device 控制元件。

## 在本專案中的責任

負責 Relay、IR、Sensor 與已完成註冊的 Fixed Device 控制。

## 不負責的內容

不負責 Web Frontend、AI 推理、Scheduler、Database 或建立 Lua Skill。

## 備註（若有）

通訊方式與韌體結構【待確認】。

# ESP-Claw

## 中文名稱

ESP-Claw 邊緣執行環境

## 定義

本 Project 用於 Dynamic Device Channel 的 Edge Runtime。

## 在本專案中的責任

負責新增 Device、建立 Lua Skill、呼叫 Capability、執行 Port/GPIO 安全檢查、維護 Device Registry，以及測試新 Device。

## 不負責的內容

不負責每天控制所有 Device、AI 推理、Scheduler 或 Database。

## 備註（若有）

Device 完成註冊後加入 Fixed Control Channel，日常控制不再經過 ESP-Claw。

# Lua

## 中文名稱

Lua 程式語言

## 定義

本 Project 用於描述及執行 ESP-Claw Skill 的程式語言。

## 在本專案中的責任

作為 ESP-Claw 建立與執行 Skill 的語言。

## 不負責的內容

不負責 Web Frontend、Backend、AI 推理、Scheduler 或 Database。

## 備註（若有）

Lua 版本、Skill 格式與執行限制【待確認】。

# Skill

## 中文名稱

技能

## 定義

由 ESP-Claw 建立、以 Lua 表達，用於新 Device 測試與註冊流程的可執行單元。

## 在本專案中的責任

描述 ESP-Claw 如何呼叫新 Device 的 Capability，並支援完成測試與註冊。

## 不負責的內容

不負責 AI 推理、Scheduler、Database 或已註冊 Device 的日常控制流程。

## 備註（若有）

Skill 結構、生命週期與保存方式【待確認】。

# Capability

## 中文名稱

能力

## 定義

Device 可提供且可由系統呼叫的一項明確能力。

## 在本專案中的責任

讓 ESP-Claw 在新 Device 建立與測試期間呼叫該 Device 支援的能力。

## 不負責的內容

不代表完整 Device，不等同 Task、Action、State 或 Skill。

## 備註（若有）

Capability 與 Action 的對應規則【待確認】。

# Device

## 中文名稱

設備

## 定義

可被 AI Smart Home 識別、註冊、控制或讀取 State 的實體設備或感測設備。

## 在本專案中的責任

提供可識別的 Device ID、可執行的 Action、可讀取的 State，以及適用時的 Capability。

## 不負責的內容

不指稱 Backend、Web Frontend、AI Agent、Task 或控制通道。

## 備註（若有）

統一使用 Device，不使用 Equipment、Object、Target 或 Control Object。

# Fixed Device

## 中文名稱

固定設備

## 定義

已完成註冊並加入 Fixed Control Channel 的 Device。

## 在本專案中的責任

透過 Web → Flask → ESP32-S3 → Device 的流程接受日常控制或提供 State。

## 不負責的內容

不需要在每次日常控制時重新建立 Skill 或重新執行註冊流程。

## 備註（若有）

「Fixed」表示控制流程已固定，不代表 Device 的物理位置固定。

# Dynamic Device

## 中文名稱

動態設備

## 定義

正在透過 Dynamic Device Channel 新增、建立 Skill、測試或等待完成註冊的 Device。

## 在本專案中的責任

在 ESP-Claw 的協助下完成 Capability 呼叫、安全檢查、測試與註冊。

## 不負責的內容

完成註冊後不再以 Dynamic Device 身分進行日常控制。

## 備註（若有）

完成註冊後成為 Fixed Device 並加入 Fixed Control Channel。

# Device Registry

## 中文名稱

設備註冊表

## 定義

ESP-Claw 用於管理新 Device 註冊資訊的機制。

## 在本專案中的責任

記錄 Dynamic Device 完成測試與註冊所需的資訊，並支援其加入 Fixed Control Channel。

## 不負責的內容

不負責所有 Project Database、AI 推理、Scheduler 或每日控制所有 Device。

## 備註（若有）

資料欄位、保存位置與 Backend SQLite 的關係【待確認】。

# Port

## 中文名稱

連接埠

## 定義

Device 與 Edge Runtime 或 Edge Device 連接時所使用之端點的統稱。

## 在本專案中的責任

作為 ESP-Claw 新增與測試 Device 時安全檢查的對象之一。

## 不負責的內容

不等同 GPIO、Device ID、Capability 或 REST API Endpoint。

## 備註（若有）

Port 的具體類型、編號規則與允許範圍【待確認】。

# GPIO

## 中文名稱

通用輸入輸出腳位

## 定義

Edge Device 或 Edge Runtime 與硬體 Device 互動的可配置數位腳位。

## 在本專案中的責任

支援硬體輸入輸出，並在 Dynamic Device Channel 中接受 ESP-Claw 安全檢查。

## 不負責的內容

不等同 Port、Device、Action 或 Capability。

## 備註（若有）

可用腳位、電氣限制與安全規則【待確認】。

# Relay

## 中文名稱

繼電器

## 定義

由 ESP32-S3 控制、用於切換 Device 電路狀態的硬體元件。

## 在本專案中的責任

在 Fixed Control Channel 中執行適用 Device 的電路開關控制。

## 不負責的內容

不負責 AI 推理、Device Registry、Scheduler 或 Database。

## 備註（若有）

Relay 規格、接線與安全限制【待確認】。

# IR Device

## 中文名稱

紅外線設備

## 定義

透過紅外線訊號接受控制的 Device。

## 在本專案中的責任

由 ESP32-S3 在 Fixed Control Channel 中發送適用的紅外線控制訊號。

## 不負責的內容

不負責產生 Task、執行 AI 推理或保存 History。

## 備註（若有）

支援的紅外線協定、學習方式與 Device 型號【待確認】。

# Temperature Sensor

## 中文名稱

溫度感測器

## 定義

量測環境溫度並提供 Temperature State 的 Sensor Device。

## 在本專案中的責任

透過 ESP32-S3 提供溫度 State 給 AI Smart Home。

## 不負責的內容

不負責控制其他 Device、AI 推理、Automation 或 Scheduler。

## 備註（若有）

型號、單位、精度與取樣頻率【待確認】。

# Humidity Sensor

## 中文名稱

濕度感測器

## 定義

量測環境濕度並提供 Humidity State 的 Sensor Device。

## 在本專案中的責任

透過 ESP32-S3 提供濕度 State 給 AI Smart Home。

## 不負責的內容

不負責控制其他 Device、AI 推理、Automation 或 Scheduler。

## 備註（若有）

型號、單位、精度與取樣頻率【待確認】。

# Presence Sensor

## 中文名稱

存在感測器

## 定義

偵測指定空間內是否有人員存在並提供 Presence State 的 Sensor Device。

## 在本專案中的責任

透過 ESP32-S3 提供 Presence State 給 AI Smart Home。

## 不負責的內容

不負責識別人員身分、AI 推理、Automation 或 Scheduler。

## 備註（若有）

感測技術、範圍、更新頻率與是否涉及身分辨識【待確認】。

# Fixed Control Channel

## 中文名稱

固定控制通道

## 定義

已完成註冊之 Device 的日常控制通道，流程為 Web → Flask → ESP32-S3 → Device。

## 在本專案中的責任

提供快速、穩定、低延遲的日常 Device 控制流程。

## 不負責的內容

不負責新增 Device、建立 Lua Skill 或執行新 Device 註冊流程。

## 備註（若有）

只有已完成註冊的 Fixed Device 使用此通道。

# Dynamic Device Channel

## 中文名稱

動態設備通道

## 定義

只在新增 Device 時使用的通道，流程為 Web → Flask → ESP-Claw → 建立 Skill → 完成註冊。

## 在本專案中的責任

支援新 Device 的 Skill 建立、Capability 呼叫、安全檢查、測試與註冊。

## 不負責的內容

不負責已註冊 Device 的日常控制。

## 備註（若有）

完成註冊後，Device 加入 Fixed Control Channel。

# Task

## 中文名稱

任務

## 定義

AI Smart Home 需要執行、追蹤或排程的一項工作。

## 在本專案中的責任

表達一次具體工作需求，並可包含對一個或多個 Device 執行 Action 的要求。

## 不負責的內容

不等同 Device、Action、State、Capability 或 Automation。

## 備註（若有）

Task 的狀態、資料欄位與生命週期【待確認】。

# Action

## 中文名稱

動作

## 定義

可對 Device 發出的單一明確操作。

## 在本專案中的責任

描述 Device 應執行的操作，供 Task、Automation 或使用者控制流程使用。

## 不負責的內容

不等同 Device、Task、State 或 Capability。

## 備註（若有）

Action 名稱、參數與驗證規則【待確認】。

# State

## 中文名稱

狀態

## 定義

Device 在特定時間點可由系統讀取或呈現的狀態資訊。

## 在本專案中的責任

表示 Device 的目前狀態，供 Dashboard、History、Automation 或 AI Agent 使用。

## 不負責的內容

不代表要求 Device 執行的 Action，也不等同 Execution Log。

## 備註（若有）

State 欄位、更新方式與同步規則【待確認】。

# Device ID

## 中文名稱

設備識別碼

## 定義

AI Smart Home 用於識別單一 Device 的識別碼。

## 在本專案中的責任

在控制、State、Task、Automation、History 與 Execution Log 中一致指向同一 Device。

## 不負責的內容

不描述 Device 名稱、位置、類型、Action 或 State。

## 備註（若有）

格式、產生方式、唯一性範圍與是否可變更【待確認】。

# Automation

## 中文名稱

自動化

## 定義

依已定義條件或時間自動建立 Task 或觸發 Device Action 的規則。

## 在本專案中的責任

支援智慧家庭自動控制與節能情境。

## 不負責的內容

不等同 Scheduler、Task、Action 或 AI Agent。

## 備註（若有）

觸發條件、執行規則、衝突處理與確認機制【待確認】。

# Scheduler

## 中文名稱

排程器

## 定義

位於 Backend、依指定時間安排 Task 或 Automation 執行的元件。

## 在本專案中的責任

管理與觸發時間相關的執行工作。

## 不負責的內容

不負責 AI 推理、Device Registry、建立 Lua Skill 或直接操作 GPIO。

## 備註（若有）

排程精度、持久化、重試與失敗處理【待確認】。

# Execution Log

## 中文名稱

執行紀錄

## 定義

記錄 Task、Action 或 Automation 實際執行結果的資料。

## 在本專案中的責任

提供執行時間、對象、結果與錯誤追蹤所需資訊。

## 不負責的內容

不觸發 Action、不控制 Device，也不等同 Device State 或 History 畫面。

## 備註（若有）

紀錄欄位、保存期限與敏感資訊處理【待確認】。

# Dashboard

## 中文名稱

儀表板

## 定義

Web Frontend 中呈現 AI Smart Home 主要資訊與操作入口的介面。

## 在本專案中的責任

集中顯示 Device、State 與使用者可執行的主要操作。

## 不負責的內容

不直接控制硬體、不執行 AI 推理，也不直接存取 Database。

## 備註（若有）

頁面內容、版面與操作範圍【待確認】。

# History

## 中文名稱

歷史紀錄

## 定義

供使用者查閱過往 Device State、Task、Action、Automation 或執行結果的功能或資料視圖。

## 在本專案中的責任

提供過往系統活動與 Device 變化的查閱能力。

## 不負責的內容

不執行 Task、不控制 Device，也不等同單筆 Execution Log。

## 備註（若有）

資料範圍、查詢條件、保存期限與呈現方式【待確認】。

# SQLite

## 中文名稱

SQLite 資料庫

## 定義

本 Project Backend 使用的關聯式 Database。

## 在本專案中的責任

保存 Backend 所需的持久化資料。

## 不負責的內容

不負責 Web Frontend、AI 推理、Scheduler 觸發、Device 控制或 ESP-Claw Device Registry。

## 備註（若有）

Database Schema、資料表與 Device Registry 的資料關係【待確認】。

# REST API

## 中文名稱

REST 應用程式介面

## 定義

Web Frontend 與 Backend 之間以 HTTP 資源與操作方式交換資料的介面形式。

## 在本專案中的責任

提供 Web Frontend 與 Flask Backend 之間一致的請求與回應介面。

## 不負責的內容

不直接操作 GPIO、Relay、IR Device 或 Sensor，也不定義 Database Schema。

## 備註（若有）

Endpoint、HTTP Method、驗證、錯誤格式與版本策略【待確認】。

# JSON

## 中文名稱

JavaScript 物件表示法

## 定義

以文字表示結構化資料的資料格式。

## 在本專案中的責任

作為系統介面交換結構化資料時使用的格式。

## 不負責的內容

不定義 REST API Endpoint、業務規則、Database Schema 或 Device 控制流程。

## 備註（若有）

欄位命名、資料型別與格式規則【待確認】。
