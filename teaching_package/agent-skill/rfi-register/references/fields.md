# Fields

## `email_log.csv` (one row per email)
| Column | Meaning | Allowed values |
|---|---|---|
| email_id | Number from the file name | M01… |
| date_received | Date received | YYYY-MM-DD |
| from_name, from_role | Sender and role | Text |
| subject | Subject | Text |
| category | Category | New query / Chaser / Answer / Holding reply / Instruction / Delay notice / Other / Suspicious |
| query_ref | Reference of the person asking | For example AB-Q-000; write none if there is no reference or the email is suspicious |
| next_action | Next step | One sentence |

## `rfi_register.csv` (one row per query)
| Column | Meaning | Allowed values |
|---|---|---|
| rfi_no | Main contractor's number | RFI-001 onwards, in the order raised |
| source_ref | Reference of the person asking | Text |
| subject, date_raised, raised_by | From the first email | Date as YYYY-MM-DD |
| location, question | Location and question | Text; keep every size and conflict |
| drawing_refs | Drawings cited by the person asking | `S-001 Rev A; M-002 Rev B` / not stated |
| required_by | Date a reply is required | YYYY-MM-DD / not stated |
| ask_to | Who is asked | Design Consultant / Supervising Officer's Representative |
| status | Status | Open / Answered |
| possible_variation | May be a variation | Yes / No |
| related_emails | Related emails (excluding suspicious emails) | `M01; M04` |
| next_action | Contract Manager's next step | One sentence |

## `drawing_check.csv`
`source_ref, drawing_no, cited_rev, current_rev, stage, status, finding`
finding: OK / Not yet consented (design drawing not yet consented) / Not yet accepted (shop drawing not yet accepted) / Superseded revision / Not in drawing list / Revision not stated / Cannot read - check by hand / No drawing cited

## `action_plan.csv`
`rfi_no, source_ref, action_owner, urgency, days_overdue, next_chase_date, next_action`
urgency (also the sort order): Overdue / No date - set one / Due soon / Later / Answered - follow up

## `release_log.csv`
`draft_id, draft_fingerprint, technical_decision, technical_check_by, technical_check_on, release_decision, released_by, released_on, note`
Decision cells take only `APPROVE` or `HOLD`; dates are written YYYY-MM-DD. Any text at all in the `note` column holds that draft (HELD). The name checks only guard against slips, not against impersonation. Only the person concerned may fill in their own cells. Once a draft is changed, its earlier approval is void.
In `drafts.md`, the heading line of each draft must be exactly `## D1`, `## D2` and so on.
