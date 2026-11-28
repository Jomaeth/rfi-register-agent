# PROJECT.md — Work context / 工作背景

> Layer 1 of 3 · 第一層。Replace the example values with your own project. 以下為示例，使用前換成自己的項目資料。

| Item 項目 | Example 示例 |
|---|---|
| Project 工程 | Demo Office Development (fictitious 虛構), design and build 設計及建造 |
| Inbox owner 收件匣主人 | Contract Manager of Contractor A（總承建商合約經理） |
| Design questions go to 設計問題問 | Design Consultant 設計顧問 |
| Extra work without written instruction 沒有書面指示的額外工作 | Supervising Officer's Representative 監督人員代表 |
| Technical check 技術確認 | Design Coordinator 設計統籌 |
| Release 放行 | Contract Manager 合約經理 |
| Inputs 輸入 | Email files (`.txt`) and `drawing_list.csv`（`drawing_no, title, current_rev, stage, status`） |
| Outputs 輸出 | `email_log.csv`, `rfi_register.csv`, `drawing_check.csv`, `action_plan.csv`, `drafts.md`, `release_log.csv` |
| Needs 所需 | Python 3.10 or later; standard library only. 只用標準函式庫。 |

## Data rules 資料規則
Use fictitious or properly cleared data only. Check your company policy and the tool's terms before uploading anything real.
只使用虛構或已獲准的資料；上載任何真實資料前，先查公司政策及工具條款。

## Folder layout 資料夾
```
rfi-register/
  SKILL.md  AGENT.md  PROJECT.md
  scripts/      next_steps.py  release_gate.py  rfi_common.py
  references/   prompt_register.md  prompt_drafts.md  fields.md  office_rules.json
```
To use it: copy the whole `rfi-register` folder into your agent's skills folder, or give the three `.md` files to any assistant that can read files.
使用方法：整個 `rfi-register` 資料夾複製到代理工具的 skills 資料夾；或把三個 `.md` 交給任何能讀檔的助理。
