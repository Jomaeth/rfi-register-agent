"""[HUM] Two-step release of drafts. This tool records and reports; it never sends anything.

  python release_gate.py init   --drafts drafts.md --log release_log.csv
  python release_gate.py status --drafts drafts.md --log release_log.csv

Step 1: the technical checker types APPROVE (or HOLD), a name and a date (YYYY-MM-DD).
Step 2: a different person types APPROVE (or HOLD), a name and a date.
People type those cells themselves. An agent must never fill them.

drafts.md may hold one optional "# title" line, then sections that each start with a line that is exactly
"## D1", "## D2" and so on. Anything else is refused, so that no text escapes approval.
Exit code of status: 0 = every draft released, 2 = waiting or held, 1 = invalid.

Any text in the note column holds that draft; clear the note only when the matter is settled.

Limit: the tool cannot prove who typed a cell. The name checks only guard against slips, not against
someone pretending to be another person. A real system needs signed-in approval.
"""
import argparse
import csv
import hashlib
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

from rfi_common import write_csv

COLS = ["draft_id", "draft_fingerprint", "technical_decision", "technical_check_by", "technical_check_on",
        "release_decision", "released_by", "released_on", "note"]
NOT_NAMES = {"ai", "aiassistant", "assistant", "agent", "bot", "claude", "grok", "chatgpt", "copilot", "tbc", "tba",
             "pending", "rejected", "donotrelease", "hold", "no", "yes", "approve", "approved", "na", "none", "nil",
             "aiagent", "claudeai", "gpt", "gemini", "theassistant", "notapproved", "declined"}


class Invalid(Exception):
    pass


def drafts_in(path):
    """Return {draft id: the exact text that needs approval (title + heading + body)}."""
    text = Path(path).read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    title, sections, current = "", {}, None
    for line in text.split("\n"):
        heading = re.fullmatch(r"## (D\d+)[ \t]*", line)
        if heading:
            current = heading.group(1)
            if current in sections:
                raise Invalid(f"draft {current} appears twice")
            sections[current] = [line]
        elif re.match(r"\s{0,3}#{1,2}(\s|$)", line):
            if current is None and not title and re.match(r"# ", line):
                title = line
            else:
                raise Invalid(f"unexpected heading: {line.strip()[:60]!r} (a draft heading is exactly '## D1')")
        elif current is None:
            if line.strip():
                raise Invalid("text before the first draft heading is not covered by any approval")
        else:
            sections[current].append(line)
    if not sections:
        raise Invalid("no drafts found; each draft starts with a line such as '## D1'")
    return {k: "\n".join([title, *v]).strip() for k, v in sections.items()}


def fingerprint(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def person(name):
    """A name reduced to its sorted words, so spacing, order, punctuation or a (title) cannot make two of one."""
    text = re.sub(r"\([^)]*\)", " ", unicodedata.normalize("NFKC", name or "").casefold())
    words = "".join(c if c.isalnum() else " " for c in text).split()
    return tuple(sorted(words))


def read_log(path):
    """Read the log strictly: exactly the expected columns, and no row with extra or missing cells."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            table = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    except UnicodeDecodeError:
        raise Invalid("the log is not UTF-8; in Excel choose 'Save as: CSV UTF-8'")
    if not table:
        raise Invalid("the log is empty")
    head = [c.strip().lower() for c in table[0]]
    if sorted(head) != sorted(COLS):
        raise Invalid("the log must have exactly these columns: " + ", ".join(COLS))
    if any(len(r) != len(head) for r in table[1:]):
        raise Invalid("a row has extra or missing cells (put quotation marks round a note that has a comma)")
    return [dict(zip(head, [c.strip() for c in r])) for r in table[1:]]


def init(drafts, log):
    if Path(log).exists():
        raise SystemExit(f"{log} already exists. Approvals are not overwritten.")
    try:
        found = drafts_in(drafts)
    except Invalid as problem:
        raise SystemExit(f"Cannot open a release log: {problem}")
    write_csv(log, COLS, [dict.fromkeys(COLS, "") | {"draft_id": k, "draft_fingerprint": fingerprint(v)}
                          for k, v in found.items()])


def step(row, decision_col, name_col, date_col, today):
    """Return (None | 'APPROVE' | 'HOLD', name, date); raise Invalid when the cells are incomplete or wrong."""
    decision, name, day = (row.get(c, "").strip() for c in (decision_col, name_col, date_col))
    if not (decision or name or day):
        return None, "", None
    if decision.upper() not in ("APPROVE", "HOLD"):
        raise Invalid(f"{decision_col} must be APPROVE or HOLD")
    key = person(name)
    joined = "".join(key)
    if len(joined) < 2 or joined in NOT_NAMES or "".join(re.findall(r"\w+", name.casefold())) in NOT_NAMES:
        raise Invalid(f"{name_col} is not a person's name")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
        raise Invalid(f"{date_col} must be a date written YYYY-MM-DD")
    try:
        when = date.fromisoformat(day)
    except ValueError:
        raise Invalid(f"{date_col} is not a real date")
    if when > today:
        raise Invalid(f"{date_col} is in the future")
    return decision.upper(), key, when


def state(row, text, today):
    """Return (state, valid)."""
    if fingerprint(text) != row.get("draft_fingerprint", ""):
        return "INVALID - draft changed after the log was made; start approval again", False
    try:
        tech, tech_name, tech_day = step(row, "technical_decision", "technical_check_by", "technical_check_on", today)
        rel, rel_name, rel_day = step(row, "release_decision", "released_by", "released_on", today)
    except Invalid as problem:
        return f"INVALID - {problem}", False
    if rel and tech != "APPROVE":
        return "INVALID - release step filled without an approved technical check", False
    if rel and (tech_name == rel_name or "".join(tech_name) == "".join(rel_name)):
        return "INVALID - the same person did both steps", False
    if rel and rel_day < tech_day:
        return "INVALID - released before the technical check", False
    if "HOLD" in (tech, rel) or row.get("note", ""):  # any note at all stops the release
        return "HELD - do not send (a HOLD decision or a note is on this row)", True
    if not tech:
        return "WAITING - technical check", True
    if not rel:
        return "WAITING - release", True
    return "RELEASED - a person may now send it", True


def status(drafts, log, today=None):
    """Return [(draft id, state, valid)]. A mismatch between drafts and log invalidates everything."""
    today = today or date.today()
    try:
        found = drafts_in(drafts)
        rows = read_log(log)
        ids = [r["draft_id"] for r in rows]
        if len(ids) != len(set(ids)):
            raise Invalid("the log has two rows for one draft")
        if set(ids) != set(found):
            raise Invalid("the drafts in the file and in the log are not the same set")
    except Invalid as problem:
        return [("ALL", f"INVALID - {problem}", False)]
    by_id = {r["draft_id"]: r for r in rows}
    return [(k, *state(by_id[k], v, today)) for k, v in found.items()]


def exit_code(result):
    if not all(valid for _, _, valid in result):
        return 1
    return 0 if all(text.startswith("RELEASED") for _, text, _ in result) else 2


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["init", "status"])
    ap.add_argument("--drafts", required=True)
    ap.add_argument("--log", required=True)
    a = ap.parse_args()
    if a.command == "init":
        init(a.drafts, a.log)
        print(f"Created {a.log}. Every draft is waiting for a person. Nothing has been sent.")
        return 0
    result = status(a.drafts, a.log)
    for draft, text, _ in result:
        print(f"{draft}: {text}")
    print("This tool does not send anything.")
    return exit_code(result)


if __name__ == "__main__":
    sys.exit(main())
