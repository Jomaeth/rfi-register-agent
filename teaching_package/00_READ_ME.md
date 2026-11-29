# RFI register from emails: teaching package

> **All people, organisations, project, drawings, dates and amounts are fictitious.**

## Purpose
It shows how the work is split: the model reads untidy email, fixed rules check and calculate, people decide and release. From a pile of emails it builds an RFI register, checks drawing revisions, assigns owners and due dates, drafts replies, and finally stops to wait for a two-step release.

## What is here
| Folder | Contents | For |
|---|---|---|
| `case1/` | A normal week of queries | Learners and instructor |
| `case2/` | Revision conflict, no date, repeated chasers, possible variation | Same |
| `case3/` | Mail that carries instructions, two-step release | Same |
| `agent-skill/rfi-register/` | An Agent Skill you can copy and use (PROJECT / AGENT / SKILL) | Learners and instructor |
| `instructor/` | Answer keys and run sheet | **Instructor only** |

> **GitHub holds only this file and `agent-skill/`. `case1/`–`case3/` and `instructor/` are on Drive; download them and copy them into `teaching_package/` in the repository.**

Inside each case:
| File | Contents | Hand out to learners? |
|---|---|---|
| `LEARNER.md` | Scenario and task, no spoilers | Yes |
| `input/` | Emails and drawing list | Yes |
| `CASE.md` | Scenario, what to watch, expected result, pass or fail | No, it has answers |
| `expected_output/` | Expected files | No |

Give learners `LEARNER.md`, `input/` and `agent-skill/`. They do not need anything else from the repository.

## How to run
1. Open an AI assistant that can read files and upload `caseN/input/all_emails.txt` and `drawing_list.csv`.
2. Paste the instructions in `agent-skill/rfi-register/references/prompt_register.md` (fill in the square brackets to suit the scenario), save the two CSV files to an output folder, then review them.
3. The drawing check, owners and dates are calculated by fixed rules, not by AI. From inside `agent-skill/rfi-register/`:

```bash
python scripts/next_steps.py --register MY_OUTPUT/rfi_register.csv --drawings MY_INPUT/drawing_list.csv --out MY_OUTPUT --as-of 2026-11-30
```

4. Draft with `references/prompt_drafts.md`, using the list of drafts in `LEARNER.md`.
5. Instructor check, from the repository root (first put the learner's five files into `outputs/my_run/`):

```bash
python tools/check_register.py --case 1 outputs/my_run
```

6. Verify the whole teaching package in one step:

```bash
python tools/verify.py
```

## Requirements
Python 3.10 or later, standard library only. No packages to install and no network needed (except for the AI tool itself).

## Where the expected outputs come from
| File | Source |
|---|---|
| `email_log.csv`, `rfi_register.csv`, `drafts.md` | Produced from the content of `instructor/source/case_data.py`. The content was written with AI (Claude) help, has **not been reviewed by a person**, and is not the result of any actual tool run. |
| `drawing_check.csv`, `action_plan.csv` | Calculated by the rules script `next_steps.py`. |
| `release_log.csv`, `release_status.txt` (case 3) | Produced by `release_gate.py`; approval cells are deliberately left empty. |

## Verified
- `python tools/verify.py` (with the case data in place): the package rebuilds from its source, the release gate stops and planted errors are caught. Without the case data the result is `INCOMPLETE`, never a pass.
- The drawing-check and action-plan keys were written separately and match the rules script.
- **Note**: for the email log, register and drafts, the expected output and the answer key come from the same source. A match shows consistency, **not correctness**.

## Not verified
- No AI tool has been run end to end on these three cases. Grok Bot has not been tried.
- The content and contract practice have not been reviewed by a contract or legal professional; office rules are teaching assumptions.
- Wording checks only raise flags on sensitive sentences; a person must read the drafts.
- The release tool cannot prove who typed a name. A real system needs signed-in approval.
