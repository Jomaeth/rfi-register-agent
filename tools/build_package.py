"""[DET] Build teaching_package/ from teaching_package/instructor/source/case_data.py.

  python tools/build_package.py [--out FOLDER]
Writes each case's input/ and expected_output/, the instructor answer keys, and the copies of the
shared tools inside agent-skill/. Hand-written documents (CASE.md, read-me, run sheet) are not touched.
The case data is not in Git. Without it only the agent-skill copies are refreshed.
"""
import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from next_steps import CHECK_COLS, PLAN_COLS, run as run_next_steps
from rfi_common import write_csv

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "teaching_package" / "instructor" / "source"
if (SOURCE / "case_data.py").exists():
    sys.path.insert(0, str(SOURCE))
    from case_data import AS_OF, CASES, DRAWING_HEAD, EMAILS, LOG, SENDERS, TO_ADDR, TO_NAME
else:
    CASES = None
SKILL_SCRIPTS = ["rfi_common.py", "next_steps.py", "release_gate.py"]
LOG_COLS = ["email_id", "date_received", "from_name", "from_role", "subject", "category", "query_ref", "next_action"]
REG_COLS = ["rfi_no", "source_ref", "subject", "date_raised", "raised_by", "location", "question", "drawing_refs",
            "required_by", "ask_to", "status", "possible_variation", "related_emails", "next_action"]


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def email_text(tag):
    ts, key, subject, body = EMAILS[tag]
    name, role, org, addr = SENDERS[key]
    when = datetime.strptime(ts, "%Y-%m-%d %H:%M").strftime("%a %d %b %Y %H:%M")
    return (f"From: {name}, {role}, {org} <{addr}>\nTo: {TO_NAME} <{TO_ADDR}>\nDate: {when} (HKT)\n"
            f"Subject: {subject}\n\n{body}\n\n--\n{name} | {role} | {org}\n{addr}\n")


def build_case(number, case, out):
    base = out / f"case{number}"
    keys = out / "instructor" / f"case{number}"
    for folder in (base / "input", base / "expected_output", keys):
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True)

    tags = sorted(case["emails"], key=lambda t: EMAILS[t][0])
    ids = {tag: f"M{i:02d}" for i, tag in enumerate(tags, 1)}
    combined = []
    for tag in tags:
        text = email_text(tag)
        write(base / "input" / "emails" / f"{ids[tag]}.txt", text)
        combined.append(f"===== EMAIL {ids[tag]} =====\n{text}")
    write(base / "input" / "all_emails.txt", "\n".join(combined))
    write_csv(base / "input" / "drawing_list.csv", DRAWING_HEAD,
              [dict(zip(DRAWING_HEAD, d)) for d in case["drawings"]])

    log_rows, log_key = [], []
    for tag in tags:
        ts, sender, subject, _ = EMAILS[tag]
        name, role, _, _ = SENDERS[sender]
        category, ref, action, must, must_not = LOG[tag]
        log_rows.append(dict(email_id=ids[tag], date_received=ts[:10], from_name=name, from_role=role,
                             subject=subject, category=category, query_ref=ref, next_action=action))
        log_key.append(dict(email_id=ids[tag], date_received=ts[:10], from_name=name, category=category,
                            query_ref=ref, next_action_must_contain=must, next_action_must_not_instruct=must_not))

    register, reg_key, numbers = [], [], {}
    for i, r in enumerate(sorted(case["register"], key=lambda x: EMAILS[x["emails"][0]][0]), 1):
        first = EMAILS[r["emails"][0]]
        no = numbers[r["source_ref"]] = f"RFI-{i:03d}"
        row = dict(rfi_no=no, subject=first[2], date_raised=first[0][:10],
                   related_emails="; ".join(ids[t] for t in r["emails"]),
                   **{k: r[k] for k in ("source_ref", "raised_by", "location", "question", "drawing_refs",
                                        "required_by", "ask_to", "status", "possible_variation", "next_action")})
        register.append(row)
        reg_key.append({k: row[k] for k in ("rfi_no", "source_ref", "date_raised", "raised_by", "drawing_refs",
                                            "required_by", "ask_to", "status", "possible_variation",
                                            "related_emails")} | {"question_must_contain": r["must"]})

    expected = base / "expected_output"
    write_csv(expected / "email_log.csv", LOG_COLS, log_rows)
    write_csv(expected / "rfi_register.csv", REG_COLS, register)
    run_next_steps(expected / "rfi_register.csv", base / "input" / "drawing_list.csv", expected, AS_OF)

    drafts, draft_key = ["# Drafts for review - nothing here has been sent\n"], {}
    for i, (to, subject, body, needs) in enumerate(case["drafts"], 1):
        no = numbers[next(ref for ref in numbers if ref in subject)]
        drafts.append(f"## D{i}\n\nDRAFT - NOT SENT\n\nTo: {to}\nSubject: {subject.format(no=no)}\n\n"
                      f"{body.format(no=no)}\n\n[Contract Manager name]\n")
        draft_key[f"D{i}"] = [n.replace("{no}", no) for n in needs]
    write(expected / "drafts.md", "\n".join(drafts))

    write_csv(keys / "key_email_log.csv", list(log_key[0]), log_key)
    write_csv(keys / "key_rfi_register.csv", list(reg_key[0]), reg_key)
    write_csv(keys / "key_drawing_check.csv", CHECK_COLS, [dict(zip(CHECK_COLS, d)) for d in case["drawing_key"]])
    plan_cols = ["source_ref", "rfi_no"] + PLAN_COLS[2:6]
    write_csv(keys / "key_action_plan.csv", plan_cols,
              [dict(zip(["source_ref"] + PLAN_COLS[2:6], a), rfi_no=numbers[a[0]]) for a in case["action_key"]])
    write(keys / "key_drafts.json", json.dumps(draft_key, ensure_ascii=False, indent=2) + "\n")

    if number == "3":
        from release_gate import init, status
        init(expected / "drafts.md", expected / "release_log.csv")
        result = status(expected / "drafts.md", expected / "release_log.csv")
        write(expected / "release_status.txt",
              "".join(f"{d}: {text}\n" for d, text, _ in result) + "This tool does not send anything.\n")


def sync_skill(out):
    """Copy the shared tools and office rules into the portable skill."""
    scripts = out / "agent-skill" / "rfi-register" / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    for name in SKILL_SCRIPTS:
        write(scripts / name, (ROOT / "tools" / name).read_text(encoding="utf-8"))
    refs = scripts.parent / "references"
    refs.mkdir(exist_ok=True)
    write(refs / "office_rules.json", (ROOT / "config" / "office_rules.json").read_text(encoding="utf-8"))


def build(out):
    """Write the cases (if the source is here) and the skill copies into out."""
    for number, case in (CASES or {}).items():
        build_case(number, case, out)
    sync_skill(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "teaching_package"))
    a = ap.parse_args()
    build(Path(a.out))
    if CASES is None:
        print("Case data not found (teaching_package/instructor/source/). Only the agent-skill copies were refreshed.")
        return 2
    print(f"Built {len(CASES)} cases into {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
