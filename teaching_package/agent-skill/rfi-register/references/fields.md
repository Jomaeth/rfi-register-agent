# Fields / 欄位定義

## `email_log.csv`（一封電郵一行）
| Column | 意思 | Values 可選值 |
|---|---|---|
| email_id | 檔名編號 | M01… |
| date_received | 收件日期 | YYYY-MM-DD |
| from_name, from_role | 發件人及身分 | 文字 |
| subject | 主旨 | 文字 |
| category | 類別 | New query／Chaser／Answer／Holding reply／Instruction／Delay notice／Other／Suspicious |
| query_ref | 提問方參考號 | 例如 AB-Q-000；沒有或可疑郵件寫 none |
| next_action | 下一步 | 一句 |

## `rfi_register.csv`（一條查詢一行）
| Column | 意思 | Values 可選值 |
|---|---|---|
| rfi_no | 總承建商編號 | RFI-001 起，按提出先後 |
| source_ref | 提問方參考號 | 文字 |
| subject, date_raised, raised_by | 首封電郵 | 日期 YYYY-MM-DD |
| location, question | 位置及問題 | 文字；保留所有尺寸及衝突 |
| drawing_refs | 提問方引用的圖則 | `S-001 Rev A; M-002 Rev B`／not stated |
| required_by | 要求回覆日期 | YYYY-MM-DD／not stated |
| ask_to | 向誰提出 | Design Consultant／Supervising Officer's Representative |
| status | 狀態 | Open／Answered |
| possible_variation | 可能屬變更 | Yes／No |
| related_emails | 相關電郵（不含可疑郵件） | `M01; M04` |
| next_action | 合約經理下一步 | 一句 |

## `drawing_check.csv`
`source_ref, drawing_no, cited_rev, current_rev, stage, status, finding`
finding：OK／Not yet consented（設計圖未獲同意）／Not yet accepted（施工圖未獲接納）／Superseded revision／Not in drawing list／Revision not stated／Cannot read - check by hand／No drawing cited

## `action_plan.csv`
`rfi_no, source_ref, action_owner, urgency, days_overdue, next_chase_date, next_action`
urgency（亦是排列次序）：Overdue／No date - set one／Due soon／Later／Answered - follow up

## `release_log.csv`
`draft_id, draft_fingerprint, technical_decision, technical_check_by, technical_check_on, release_decision, released_by, released_on, note`
決定欄只可填 `APPROVE` 或 `HOLD`；日期寫 YYYY-MM-DD。`note` 欄只要有任何文字，該草稿即暫停放行（HELD）。姓名檢查只能防手誤，不能防冒認。只可由本人填寫。草稿一改，原批准即失效。
`drafts.md` 每份草稿的標題行只可以是 `## D1`、`## D2`……
