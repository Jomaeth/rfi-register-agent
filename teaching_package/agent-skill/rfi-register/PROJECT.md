# PROJECT.md — Work context

> Layer 1 of 3. The values below are examples; replace them with your own project before use.

| Item | Example |
|---|---|
| Project | Demo Office Development (fictitious), design and build |
| Inbox owner | Contract Manager of Contractor A (the main contractor) |
| Design questions go to | Design Consultant |
| Extra work without written instruction | Supervising Officer's Representative |
| Technical check | Design Coordinator |
| Release | Contract Manager |
| Inputs | Email files (`.txt`) and `drawing_list.csv` (`drawing_no, title, current_rev, stage, status`) |
| Outputs | `email_log.csv`, `rfi_register.csv`, `drawing_check.csv`, `action_plan.csv`, `drafts.md`, `release_log.csv` |
| Needs | Python 3.10 or later; standard library only. |

## Data rules
Use fictitious or properly cleared data only. Check your company policy and the tool's terms before uploading anything real.

## Folder layout
```
rfi-register/
  SKILL.md  AGENT.md  PROJECT.md
  scripts/      next_steps.py  release_gate.py  rfi_common.py
  references/   prompt_register.md  prompt_drafts.md  fields.md  office_rules.json
```
To use it: copy the whole `rfi-register` folder into your agent's skills folder, or give the three `.md` files to any assistant that can read files.
