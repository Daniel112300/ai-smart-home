# Autonomous AI

- `suggest_only`：只建立建議，不執行。
- `safe_auto`：只允許 Policy 內定義的低風險 Action。
- `full_auto`：仍受 Device、Action 白名單與所有安全限制約束。

預設 `enabled=false`、`mode=suggest_only`。

Cooldown、Execution Lock、Target-State Skip、Duplicate Suppression、Daily Limit、Minimum Confidence、Sensor Stale Blocking、Provider Unavailable Blocking 必須先於執行。OAuth、Settings、任意 HTTP、Shell、GPIO 與未列入白名單的動作永遠不可由 Autonomous AI 執行。

只保存 Reasoning Summary，不保存 Chain of Thought。
