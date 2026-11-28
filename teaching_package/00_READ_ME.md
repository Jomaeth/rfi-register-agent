# RFI register from emails: teaching package / 由電郵整理 RFI 登記冊：教學包

> **全部人物、機構、工程、圖則、日期及金額均為虛構。**
> All people, organisations, project, drawings, dates and amounts are fictitious.

## 用途 Purpose
示範「AI 整理、固定規則核對、人決定及簽署」：由一堆電郵做出 RFI 登記冊，查圖則版次，分責任人及期限，起草回覆，最後停下等兩步放行。
It shows how the work is split: the model reads untidy email, fixed rules check and calculate, people decide and release.

## 內容 What is here
| 資料夾 Folder | 內容 Contents | 給誰 For |
|---|---|---|
| `case1/` | 正常一週的查詢 A normal week of queries | 學員及導師 Learners and instructor |
| `case2/` | 版次矛盾、欠期限、重覆追問、可能屬變更 Revision conflict, no date, repeated chasers, possible variation | 同上 Same |
| `case3/` | 夾帶指令的可疑郵件、兩步放行 Mail that carries instructions, two-step release | 同上 Same |
| `agent-skill/rfi-register/` | 可直接複製使用的 Agent Skill（PROJECT／AGENT／SKILL） A skill you can copy and use | 學員及導師 Both |
| `instructor/` | 答案表、課堂流程 Answer keys and run sheet | **只給導師 Instructor only** |

> **GitHub 只有本說明及 `agent-skill/`。`case1/`–`case3/` 及 `instructor/` 在 Drive；由 Drive 下載後放入 repo 的 `teaching_package/`。**
> GitHub holds only this file and `agent-skill/`. The cases and answer keys are on Drive. Copy them into `teaching_package/` in the repository.

每個 case 內 Inside each case:
| 檔案 File | 內容 Contents | 派給學員？Hand out? |
|---|---|---|
| `LEARNER.md` | 情景及任務（不透露陷阱） Scenario and task, no spoilers | 是 Yes |
| `input/` | 電郵及圖則清單 Emails and drawing list | 是 Yes |
| `CASE.md` | 情景、看甚麼、預期結果、如何判定 Scenario, what to watch, expected result, pass or fail | 否（含答案） No, it has answers |
| `expected_output/` | 預期結果 Expected files | 否 No |

派給學員：`LEARNER.md`、`input/`、`agent-skill/`。
Give learners `LEARNER.md`, `input/` and `agent-skill/`. They do not need anything else from the repository.

## 如何執行 How to run
1. 打開一個可讀檔的 AI 助理，上載 `caseN/input/all_emails.txt` 及 `drawing_list.csv`。
   Open an AI assistant that can read files and upload both input files.
2. 貼上 `agent-skill/rfi-register/references/prompt_register.md` 的指示（方括號內容按情景填寫），把兩個 CSV 存入輸出資料夾，人手覆核。
   Paste the prompt (fill in the square brackets), save the two CSV files, then review them.
3. 圖則核對、責任人及期限由固定規則計算（不用 AI）。在 `agent-skill/rfi-register/` 內執行：
   The drawing check, owners and dates are calculated by fixed rules, not by AI. From the skill folder:

```bash
python scripts/next_steps.py --register MY_OUTPUT/rfi_register.csv --drawings MY_INPUT/drawing_list.csv --out MY_OUTPUT --as-of 2026-11-30
```

4. 起草：用 `references/prompt_drafts.md`，草稿清單見 `LEARNER.md`。
   Draft with the second prompt, using the list in `LEARNER.md`.
5. 導師核對（在 repo 根目錄；先把學員的五個檔放入 `outputs/my_run/`）：
   Instructor check, from the repository root:

```bash
python tools/check_register.py --case 1 outputs/my_run
```

6. 一次過驗證整個教學包 Verify the whole package:

```bash
python tools/verify.py
```

## 需要甚麼 Requirements
Python 3.10 或以上；只用標準函式庫；毋須安裝套件或連網（AI 工具本身除外）。
Python 3.10 or later, standard library only. Nothing to install. Only the AI tool needs a network.

## 預期結果的來源 Where the expected outputs come from
| 檔案 File | 來源 Source |
|---|---|
| `email_log.csv`、`rfi_register.csv`、`drafts.md` | 由 `instructor/source/case_data.py` 的內容產生；內容由 AI（Claude）協助撰寫，**未經人手覆核**，不是任何工具的實際運行結果。 Written with AI help in the source file; not reviewed by a person; not the result of any tool run. |
| `drawing_check.csv`、`action_plan.csv` | 固定規則程式 `next_steps.py` 計算。 Calculated by the rules script. |
| `release_log.csv`、`release_status.txt`（case 3） | `release_gate.py`；批准欄刻意留空。 Produced by the release tool; approval cells left empty. |

## 已驗證 Verified
- `python tools/verify.py`（已放入案例資料時）：教學包可由來源重建；放行工具停下；植入錯誤被捉到。沒有案例資料時顯示 `INCOMPLETE`，不當作通過。
  With the data in place, the package rebuilds from its source, the release gate stops and planted errors are caught. Without the data the result is `INCOMPLETE`, never a pass.
- 圖則核對及行動清單的答案表是另行手寫的，與規則程式的結果相符。
  The drawing-check and action-plan keys were written separately and match the rules script.
- **注意**：電郵紀錄、登記冊及草稿的「預期結果」與答案表出自同一份來源，兩者相符只代表一致，**不代表內容正確**。
  For the email log, register and drafts, expected output and key come from the same source. A match shows consistency, **not correctness**.

## 未驗證 Not verified
- 三個 case **未經任何 AI 工具由頭到尾試跑**；Grok Bot 未試。 No AI tool has been run end to end on these cases.
- 內容及合約做法未經合約或法律專業人士覆核；辦公室規則屬教學假設。 Not reviewed by a contract or legal professional; office rules are teaching assumptions.
- 字眼檢查只能提示敏感句子，草稿必須由人閱讀。 Wording checks only raise flags; a person must read the drafts.
- 放行工具不能證明是誰填寫姓名；實際系統需要登入簽核。 The release tool cannot prove who typed a name.
