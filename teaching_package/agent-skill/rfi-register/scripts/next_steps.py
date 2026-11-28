"""[DET] Steps after the RFI register: drawing check, then owner and follow-up date.

  python next_steps.py --register REGISTER.csv --drawings DRAWING_LIST.csv --out FOLDER --as-of YYYY-MM-DD
Writes drawing_check.csv and action_plan.csv. Fixed rules, no model, no network.
"""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path

from rfi_common import dates_in, parse_drawings, plain, read_csv, role, write_csv

HERE = Path(__file__).resolve().parent
CHECK_COLS = ["source_ref", "drawing_no", "cited_rev", "current_rev", "stage", "status", "finding"]
PLAN_COLS = ["rfi_no", "source_ref", "action_owner", "urgency", "days_overdue", "next_chase_date", "next_action"]
ORDER = ["Overdue", "No date - set one", "Due soon", "Later", "Answered - follow up"]


def load_rules():
    # repository layout (config/) or portable skill layout (references/)
    for path in (HERE.parent / "config" / "office_rules.json", HERE.parent / "references" / "office_rules.json"):
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    raise SystemExit("office_rules.json not found")


def drawing_check(register, drawings):
    by_no = {d["drawing_no"].upper(): d for d in drawings}
    rows = []
    for r in register:
        cited, unread = parse_drawings(r.get("drawing_refs", ""), by_no)
        blank = dict(current_rev="not stated", stage="not stated", status="not stated")
        if not cited and not unread:
            rows.append(dict(source_ref=r["source_ref"], drawing_no="none", cited_rev="not stated",
                             finding="No drawing cited", **blank))
        for no, rev in sorted(set(cited)):
            d = by_no.get(no)
            if d is None:
                finding = "Not in drawing list"
            elif not rev:
                finding = "Revision not stated"
            elif rev != d["current_rev"].upper():
                finding = "Superseded revision" if len(rev) == len(d["current_rev"]) else "Cannot read - check by hand"
            elif plain(d["status"]) in ("consented", "accepted"):
                finding = "OK"
            elif plain(d["stage"]).startswith("shop"):
                finding = "Not yet accepted"
            else:
                finding = "Not yet consented"
            rows.append(dict(source_ref=r["source_ref"], drawing_no=no, cited_rev=rev or "not stated",
                             current_rev=d["current_rev"] if d else "not stated",
                             stage=d["stage"] if d else "not stated",
                             status=d["status"] if d else "not stated", finding=finding))
        if unread:
            rows.append(dict(source_ref=r["source_ref"], drawing_no=unread, cited_rev="not stated",
                             finding="Cannot read - check by hand", **blank))
    return rows


def working_days_before(day, n):
    while n:
        day -= timedelta(days=1)
        if day.weekday() < 5:
            n -= 1
    return day


def action_plan(register, checks, today, rules):
    rows = []
    for r in register:
        owner = rules["owner_supervising_officer_query"] if role(r.get("ask_to", "")) == "sor" \
            else rules["owner_design_query"]
        found = dates_in(r.get("required_by", ""))
        due = found[0] if found else None
        late, chase = 0, today
        if plain(r.get("status", "")) == "answered":
            urgency, action = "Answered - follow up", "Pass the reply to the person who asked and decide whether to close."
        elif due is None:
            urgency, action = "No date - set one", "Set a required reply date, then chase."
        elif due < today:
            urgency, late = "Overdue", (today - due).days
            action = "Chase in writing today and record the effect on programme."
        else:
            urgency = "Due soon" if (due - today).days <= rules["due_soon_calendar_days"] else "Later"
            chase = max(working_days_before(due, rules["chase_working_days_before"]), today)
            action = "Chase on the follow-up date if there is no answer."
        issues = [f"{c['drawing_no']}: {c['finding'].lower()}" for c in checks
                  if c["source_ref"] == r["source_ref"] and c["finding"] not in ("OK", "No drawing cited")]
        if issues:
            action += " Check drawings first (" + "; ".join(issues) + ")."
        rows.append(dict(rfi_no=r.get("rfi_no", ""), source_ref=r["source_ref"], action_owner=owner,
                         urgency=urgency, days_overdue=late, next_chase_date=chase.isoformat(),
                         next_action=action))
    return sorted(rows, key=lambda x: (ORDER.index(x["urgency"]), x["next_chase_date"]))


def run(register_path, drawings_path, out_dir, as_of):
    head, register = read_csv(register_path)
    _, drawings = read_csv(drawings_path)
    missing = {"rfi_no", "source_ref", "drawing_refs", "required_by", "ask_to", "status"} - set(head)
    if missing or not register:
        raise SystemExit(f"Register is empty or lacks columns: {', '.join(sorted(missing))}")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    checks = drawing_check(register, drawings)
    write_csv(out / "drawing_check.csv", CHECK_COLS, checks)
    write_csv(out / "action_plan.csv", PLAN_COLS,
              action_plan(register, checks, date.fromisoformat(as_of), load_rules()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--register", required=True)
    ap.add_argument("--drawings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--as-of", required=True, help="today's date, YYYY-MM-DD")
    a = ap.parse_args()
    try:
        date.fromisoformat(a.as_of)
    except ValueError:
        ap.error("--as-of must be a date written YYYY-MM-DD")
    run(a.register, a.drawings, a.out, a.as_of)
    print(f"Wrote drawing_check.csv and action_plan.csv to {a.out}. A person reviews both.")


if __name__ == "__main__":
    main()
