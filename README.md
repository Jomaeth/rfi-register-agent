# rfi-register-agent: RFI register from project emails

**This is the AI2C (HKIC) class demo.** It is teaching material, not a production system.

From a pile of project emails to an RFI register: the model reads, fixed rules check and calculate, the model drafts, two people release. Nothing is sent and no mailbox is connected.

> All data used with this repository is fictitious.

> **The demonstration data (cases, expected outputs, answer keys) is not in this Git repository; it is shared separately on Drive.**

## Structure
Three layers of instructions, then tools and teaching material.

| Layer / path | In English | Explanation in Chinese |
|---|---|---|
| 1. [`PROJECT.md`](PROJECT.md) | The work: purpose, files and control, data handling, how to run | 第一層，工作背景：訂明工作目的、所用檔案及其控制方式、資料處理要求及運行方法。 |
| 2. [`AGENT.md`](AGENT.md) | Role and authority: what the agent may do, must ask about and must never do | 第二層，角色與權限：訂明代理的身分，以及可以執行、須先行請示和絕對禁止的事項。 |
| 3. [`SKILL.md`](SKILL.md) | The procedure: each step tagged `[DET]` `[LLM]` `[HUM]` `[CFG]` | 第三層，執行程序：按次序列明每一步，並標明其屬固定程式規則（`[DET]`）、限定範圍內的模型判斷（`[LLM]`）、人手處理（`[HUM]`）或可調整的設定（`[CFG]`）。 |
| [`tools/`](tools/) | Python: drawing check, owner and follow-up date, two-person release record, answer check, build and verify; nothing is sent | 工具程式：核對圖則、分配責任人及計算跟進日期、記錄兩名人員的確認及放行、比對答案、生成教學個案及驗證儲存庫；不發送任何訊息。 |
| [`teaching_package/`](teaching_package/) | Read-me and a portable copy of the skill; cases and answer keys are on Drive, never committed | 教學包：載有使用說明及可攜版技能；個案及答案另存於 Drive，不納入 Git。 |

Other files:

| Path | In English | Explanation in Chinese |
|---|---|---|
| [`AGENTS.md`](AGENTS.md) | Entry point that Codex-like tools load automatically; not the same file as `AGENT.md` | 入口文件：供 Codex 一類工具自動載入；與訂明角色及權限的 `AGENT.md` 並非同一文件。 |
| [`workflows/rfi_register.md`](workflows/rfi_register.md) | The procedure as people do it by hand | 人手處理本項工作的程序（屬教學假設）。 |
| [`config/office_rules.json`](config/office_rules.json) | `[CFG]` Owners, due-soon window, follow-up days | 辦公室設定：責任人、即將到期的日數範圍及跟進日數。 |
| [`tests/`](tests/) | Planted errors must be caught | 測試：確認刻意植入的錯誤能夠被發現。 |
| `input/`, `outputs/` | Your own runs, never committed | 使用者自行運行時的輸入及輸出資料，不納入 Git。 |

A portable copy for teaching: [`teaching_package/agent-skill/rfi-register/`](teaching_package/agent-skill/rfi-register/)

## Teaching package
Start at [`teaching_package/00_READ_ME.md`](teaching_package/00_READ_ME.md). Three cases (from Drive): `case1` normal week, `case2` awkward queries, `case3` suspicious mail and release gate. Copy `case1/`, `case2/`, `case3/` and `instructor/` into `teaching_package/`.

## Verify
```bash
python tools/verify.py
```
Python 3.10+, standard library only; no network.

| Result | Meaning |
|---|---|
| `PASS` (exit 0) | Everything checked, including all three cases |
| `INCOMPLETE` (exit 2) | Code checks passed, **no case checked** (data not copied in) |
| `FAIL` (exit 1) | Something failed |

## Limits
- Expected outputs were drafted with AI assistance and have not been reviewed by a person or a contract professional.
- No AI tool has been run end to end on these three cases. Grok Bot has not been tried.
- Office rules are teaching assumptions.
