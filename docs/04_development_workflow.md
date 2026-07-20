# 開發流程

## 目錄

- [文件目的](#文件目的)
- [文件範圍](#文件範圍)
- [Git Workflow](#git-workflow)
- [Requirement 與 Documentation](#requirement-與-documentation)
- [GitHub Issue 規則](#github-issue-規則)
- [Branch Naming](#branch-naming)
- [Development 規則](#development-規則)
- [Commit Convention](#commit-convention)
- [Pull Request 規則](#pull-request-規則)
- [Review 與 Merge](#review-與-merge)
- [Release](#release)
- [待確認事項](#待確認事項)

## 文件目的

本文件定義 AI Smart Home Project 的 Git Workflow、Branch、Commit、GitHub Issue、Pull Request、Review、Merge 與 Release 規則，讓四位組員以一致且可追蹤的方式協作。

## 文件範圍

本文件規範從 Requirement 到 Release 的標準工作流程。本文件不建立實際 GitHub Issue、Pull Request、GitHub Action 或 Release，也不決定尚未確認的自動化工具。

## Git Workflow

```text
Requirement
    ↓
Documentation
    ↓
GitHub Issue
    ↓
Create Branch
    ↓
Development
    ↓
Pull Request
    ↓
Review
    ↓
Merge
    ↓
Release
```

標準流程不可跳過必要的規格確認與 Review。若工作只修改 Documentation，仍須遵守 Branch、Pull Request 與 Review 規則。

## Requirement 與 Documentation

1. 先確認 Requirement 的目的、範圍與 Acceptance Criteria。
2. 影響 Architecture、Terminology、API、Database、Hardware 或跨 Module 邊界時，先更新正式 Documentation。
3. 未確認事項一律標示為【待確認】，不得在 Development 階段自行補完假設。
4. Documentation 確認後，再建立或更新對應的 GitHub Issue。

## GitHub Issue 規則

大功能開始前必須先建立 GitHub Issue。每個 Issue 必須包含以下欄位：

| Field | 說明 |
|---|---|
| Title | 清楚描述工作成果。 |
| Description | 說明背景、目的、範圍與限制。 |
| Acceptance Criteria | 列出可驗證的完成條件。 |
| Priority | 標示工作優先順序；正式分級【待確認】。 |
| Labels | 標示 Module 或工作類型；正式 Label 清單【待確認】。 |
| Status | 標示目前進度；正式 Status 流程【待確認】。 |

Issue 應聚焦單一主要目標。若範圍過大，應拆分為可獨立 Review 與驗證的工作。

## Branch Naming

Branch 名稱全部使用英文小寫；多個單字以連字號 `-` 分隔，並遵守下列格式：

| 工作類型 | 格式 | 範例 |
|---|---|---|
| Feature | `feature/<module>-<description>` | `feature/frontend-device-list` |
| Fix | `fix/<module>-<description>` | `fix/backend-task-validation` |
| Documentation | `docs/<description>` | `docs/development-workflow` |
| Refactor | `refactor/<module>` | `refactor/backend` |
| Test | `test/<module>` | `test/esp32` |

不得直接在 `main` 進行修改。每項工作應從適當基準建立獨立 Branch。

## Development 規則

- Development 內容必須符合已確認的 Requirement、Documentation 與 Issue 範圍。
- 一個 Branch 聚焦一項主要工作，避免混入無關修改。
- 修改跨 Module 介面前，必須先確認相關 Owner 與規格。
- 開發期間依工作內容執行必要驗證，驗證方式【待確認】。
- 發現範圍外需求時，回到 Requirement 與 Documentation 流程，不自行擴大實作。

## Commit Convention

Commit Message 使用 `<type>: <description>` 格式。

| Type | 使用時機 | 範例 |
|---|---|---|
| `feat:` | 新增功能 | `feat: add device list view` |
| `fix:` | 修正錯誤 | `fix: handle offline device state` |
| `docs:` | 修改文件 | `docs: update development workflow` |
| `refactor:` | 重構且不改變外部行為 | `refactor: reorganize backend service` |
| `test:` | 新增或修改測試 | `test: add device task validation` |
| `chore:` | 維護性工作 | `chore: update project metadata` |

Commit 應保持單一目的、描述清楚，且不得包含與本次工作無關的檔案。

## Pull Request 規則

- 一個 Pull Request（PR）對應一個主要功能或主要變更。
- Merge 前至少需一位組員完成 Review。
- 不得直接修改或直接提交至 `main`。
- Documentation 修改也需要 PR。
- 大功能需先建立 GitHub Issue。
- PR 內容必須符合對應 Issue、Acceptance Criteria 與已確認規格。
- PR 應說明變更內容、驗證結果及尚未解決事項。
- PR 不應包含無關修改。

## Review 與 Merge

Review 應確認：

- 變更符合 Requirement、Documentation 與 Acceptance Criteria。
- 命名與格式符合 Coding Convention。
- 未跨越 Module 責任邊界。
- 未自行加入未確認技術或設計。
- 相關驗證已完成，錯誤與限制已說明。
- Documentation 與實作不存在已知不一致。

Review 通過且必要問題已處理後才能 Merge 至 `main`。Merge 方式【待確認】。

## Release

Release 只能包含已完成 Review 並 Merge 的內容。每次 Release 前應確認範圍、文件、驗證結果與已知限制。

Version Naming、Release Notes 格式、Release 頻率與發布方式均【待確認】。

## 待確認事項

- Priority 正式分級。
- GitHub Labels 正式清單。
- Issue Status 流程。
- 測試與驗證標準。
- Merge 方式。
- Version Naming 與 Release 流程。
- Branch 保留或刪除規則。
- 緊急 Fix 流程。

以上事項不得由本文件自行決定。
