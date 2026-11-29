# PROJECT.md — RFI Register Agent

> Layer 1 of 3 · **The work context: what is being done, with what, by whom.**
> Layer 2 `AGENT.md` = role and authority · Layer 3 `SKILL.md` = procedure.

## 1. Purpose
Turn project emails into a draft email log and RFI register, check cited drawings, set owners and follow-up dates, draft replies and stop for a two-step release.

Decision owner: the Contract Manager. The agent prepares; people decide.

## 2. Files and control
| Path | Control | Purpose |
|---|---|---|
| `SKILL.md`, `AGENT.md`, `PROJECT.md` | `[LLM]` bound | Instructions the model follows |
| `workflows/rfi_register.md` | `[HUM]` | The human procedure |
| `config/office_rules.json` | `[CFG]` | Owners, due-soon window, follow-up days |
| `tools/next_steps.py` | `[DET]` | Drawing check, owner and date |
| `tools/release_gate.py` | `[HUM]` record | Records two-step release; never sends |
| `tools/check_register.py` | `[DET]` | Cell-by-cell comparison with answer keys |
| `tools/build_package.py` | `[DET]` | Builds the cases from their source; refreshes the skill copies |
| `teaching_package/case*/`, `instructor/` | — | Demonstration data and answer keys. **Shared on Drive, never committed.** |
| `tools/verify.py` | `[DET]` | Re-checks everything from a clean copy |
| `input/`, `outputs/` | — | Your own runs. **Never committed.** |

## 3. Data handling
- Demonstration data is not committed. It is fictitious, uses the reserved `.test` domain and neutral organisation names, and is shared on Drive.
- Real correspondence is confidential. Check company policy and tool terms before using any.
- No mailbox connection is part of this skill.

## 4. Environment and run
Python 3.10 or later, standard library only. Run from the repository root.

```bash
python tools/verify.py
python tools/next_steps.py --register outputs/rfi_register.csv --drawings input/drawing_list.csv --out outputs --as-of YYYY-MM-DD
python tools/release_gate.py status --drafts outputs/drafts.md --log outputs/release_log.csv
```
