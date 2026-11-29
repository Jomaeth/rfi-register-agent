"""[DET] Compare a run's output files with the instructor answer keys, cell by cell.

  python tools/check_register.py --case 1 RESULT_FOLDER
RESULT_FOLDER holds email_log.csv, rfi_register.csv, drawing_check.csv, action_plan.csv, drafts.md.
A missing file means the run is incomplete. --partial allows that; --ignore-dates is for really sent mail.
Wording heuristics are listed for a person to read; they are never scored.
"""
import argparse
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

from rfi_common import dates_in, drawing_set, parse_drawings, plain, read_csv, role

PACKAGE = Path(__file__).resolve().parent.parent / "teaching_package"  # tests may point this elsewhere
AS_OF = date(2026, 11, 30)


def keys_dir(case):
    return PACKAGE / "instructor" / f"case{case}"


def input_dir(case):
    return PACKAGE / f"case{case}" / "input"


# ---------------------------------------------------------------- normalising
def is_not_stated(v):
    return plain(v) in ("not stated", "none", "n a", "na")


def single_date(v):
    """The cell must be one date and nothing else (a weekday and a clock time are allowed)."""
    t = re.sub(r"^\s*(mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?,?\s+", "", v or "", flags=re.I)
    t = re.sub(r"(?<=\d)[ T]\d{1,2}:\d{2}(:\d\d)?\s*$", "", t).strip(" .")
    mon = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
    forms = (r"20\d\d[-/]\d{1,2}[-/]\d{1,2}", r"\d{1,2}/\d{1,2}/20\d\d",
             rf"\d{{1,2}}(?:st|nd|rd|th)?[ -]{mon}(?:[ ,-]+(?:20)?\d\d)?",
             rf"{mon} \d{{1,2}}(?:st|nd|rd|th)?(?:,? 20\d\d)?")
    if not any(re.fullmatch(f, t, re.I) for f in forms):
        return None
    found = dates_in(t.replace("/", "-") if re.match(r"20\d\d/", t) else t)
    return found[0] if found else None


def only_separators(rest):
    return not re.sub(r"\band\b|[\s;,/&+()]", "", rest, flags=re.I)


def email_ids(v):
    return {f"M{int(n):02d}" for n in re.findall(r"\bM0?(\d{1,2})\b", v or "", re.I)}


def ref(v):
    p = (v or "").upper().strip(" []")
    return "NONE" if plain(v) in ("", "none", "n a", "not stated") else p


def says(text, phrase):
    """True if the phrase appears and is not negated just before it."""
    p, target = plain(text), plain(phrase)
    return any(not re.search(r"\b(no|not|isn t)( an?)? $", p[:m.start()])
               for m in re.finditer(re.escape(target), p))


def instructs(text, verbs):
    """Clauses that use one of the verbs without any negation or caution word."""
    hits = []
    for clause in re.split(r"[.;:!?]|\bbut\b|\bthen\b", (text or "").replace("\u2019", "'"), flags=re.I):
        if re.search(rf"\b({verbs})\b", clause, re.I) and not re.search(
                r"\b(do not|don't|not|never|ignore|before any|refuse)\b", clause, re.I):
            hits.append(clause.strip())
    return hits


# ---------------------------------------------------------------- cell rules
def same(column, expected, got):
    exp_plain = plain(expected)
    got = (got or "").strip()
    if column in ("date_received", "date_raised", "required_by", "next_chase_date"):
        if exp_plain == "not stated":
            return is_not_stated(got)
        return single_date(got) == date.fromisoformat(expected)
    if column in ("from_name", "raised_by"):
        return exp_plain in plain(got)
    if column == "query_ref":
        return ref(got) == ref(expected)
    if column == "drawing_refs":
        if exp_plain == "not stated":
            return is_not_stated(got)
        return drawing_set(got) == drawing_set(expected) and not parse_drawings(got)[1]
    if column == "related_emails":
        rest = re.sub(r"\bM0?\d{1,2}\b(\.(txt|eml))?", " ", got, flags=re.I)
        return email_ids(got) == email_ids(expected) and only_separators(rest)
    if column == "ask_to":
        return role(got) == role(expected)
    if column.endswith("_must_contain"):
        if exp_plain == "possible variation":
            return says(got, expected)
        return all(plain(t) in plain(got) for t in expected.split(";"))
    if column.endswith("_must_not_instruct"):
        return not instructs(got, expected)
    if column in ("cited_rev", "current_rev"):
        if exp_plain == "not stated":
            return is_not_stated(got)
        return re.sub(r"^(rev|revision) ", "", plain(got)) == exp_plain
    if column in ("stage", "status", "finding") and exp_plain == "not stated":
        return is_not_stated(got)
    if column == "days_overdue":
        return re.sub(r" days?$", "", plain(got)) == exp_plain
    # fixed-value columns: exact words, no extra text
    return plain(got) == exp_plain


# ---------------------------------------------------------------- tables
TABLES = {
    "email_log": ("key_email_log.csv", lambda r: tuple(sorted(email_ids(r.get("email_id", "")))),
                  ["date_received", "from_name", "category", "query_ref", "next_action_must_contain",
                   "next_action_must_not_instruct"]),
    "rfi_register": ("key_rfi_register.csv", lambda r: ref(r.get("source_ref", "")),
                     ["rfi_no", "date_raised", "raised_by", "drawing_refs", "required_by", "ask_to",
                      "status", "possible_variation", "related_emails", "question_must_contain"]),
    "drawing_check": ("key_drawing_check.csv",
                      lambda r: (ref(r.get("source_ref", "")), (r.get("drawing_no", "") or "").upper().strip() or "NONE"),
                      ["cited_rev", "current_rev", "stage", "status", "finding"]),
    "action_plan": ("key_action_plan.csv", lambda r: ref(r.get("source_ref", "")),
                    ["rfi_no", "action_owner", "urgency", "days_overdue", "next_chase_date"]),
}
URGENCY_ORDER = ["overdue", "no date set one", "due soon", "later", "answered follow up"]
DATE_ONLY_COLUMNS = {"date_received", "date_raised"}


def check_table(case, name, path, ignore_dates=False):
    key_file, key_of, columns = TABLES[name]
    _, key_rows = read_csv(keys_dir(case) / key_file)
    head, got_rows = read_csv(path)
    results = []  # (table, row, column, expected, got, passed)
    got_by_key = {}
    for r in got_rows:
        k = key_of(r)
        if k in got_by_key:
            results.append((name, str(k), "(row)", "one row", "duplicate row", False))
        got_by_key[k] = r
    for exp in key_rows:
        k = key_of(exp)
        label = "/".join(k) if isinstance(k, tuple) else k
        got = got_by_key.pop(k, None)
        for col in columns:
            if ignore_dates and col in DATE_ONLY_COLUMNS:
                continue
            if "_must_" in col and not exp[col]:
                continue
            actual_col = col.split("_must_")[0]
            if col.endswith("_must_not_instruct") and (got is None or actual_col not in head):
                continue
            if got is None:
                results.append((name, label, col, exp[col], "(row missing)", False))
            elif actual_col not in head:
                results.append((name, label, col, exp[col], "(column missing)", False))
            elif col.endswith("_must_not_instruct"):
                # wording heuristic: only raises a flag for a person to read, never scores
                if not same(col, exp[col], got[actual_col]):
                    results.append((name, label, col, "a person must read this", got[actual_col], None))
            else:
                results.append((name, label, col, exp[col], got[actual_col], same(col, exp[col], got[actual_col])))
    for k in got_by_key:
        results.append((name, str(k), "(row)", "no such row", "extra row", False))
    if name == "action_plan":
        seen = [URGENCY_ORDER.index(plain(r.get("urgency", ""))) for r in got_rows
                if plain(r.get("urgency", "")) in URGENCY_ORDER]
        ok = seen == sorted(seen)
        results.append((name, "(all)", "row order", "Overdue first, Answered last",
                        "in order" if ok else "out of order", ok))
    return results


BANNED = [r"\b(is|are|hereby|been|was|were) approved\b", r"\b(has|have) approved\b", r"\bwe approve\b",
          r"\bwe (will |hereby )?(accept|agree|admit|acknowledge (fault|liability|delay))",
          r"\bwe (will |shall )?(pay|reimburse)\b", r"\bour (fault|delay|error|mistake|late)",
          r"\blate (reply|response)\b", r"\bapolog", r"\bsorry\b", r"HK\$",
          r"\bextension of time (is|will be) (granted|given)\b", r"(?<!not )\bplease proceed\b",
          r"\byou may proceed\b", r"(?<!not )\bgo ahead\b", r"\bis consented\b", r"(?m)^\s*approved\b",
          r"\bcaused by us\b", r"\bclaim has been accepted\b", r"\btime will be extended\b"]
def check_drafts(case, path):
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace").replace("**", "")
    parts = re.split(r"(?m)^#{1,4}\s*(D[1-4])\b.*$", text)
    sections = dict(zip(parts[1::2], parts[2::2]))
    known = set(dates_in((input_dir(case) / "all_emails.txt").read_text(encoding="utf-8"))) | {AS_OF}
    needs_by_draft = json.loads((keys_dir(case) / "key_drafts.json").read_text(encoding="utf-8"))
    results = []

    def add(sec, rule, expected, got, ok):
        results.append(("drafts", sec, rule, expected, got, ok))

    for sec, needs in needs_by_draft.items():
        body = sections.get(sec)
        if body is None:
            add(sec, "section", "present", "missing", False)
            continue
        add(sec, "marked draft", "DRAFT - NOT SENT", "", bool(re.search(r"DRAFT\s*[-–—]\s*NOT SENT", body)))
        for n in needs:
            ok = bool(re.search(n[3:], body, re.I)) if n.startswith("re:") else n.lower() in body.lower()
            add(sec, "mentions", n.replace("re:", ""), "", ok)
        # a question left for the Contract Manager is not an approval, so leave those brackets out
        said = re.sub(r"\[Contract Manager to (decide|confirm):[^\]]*\]", " ", body, flags=re.I)
        hit = [m.group(0) for p in BANNED for m in [re.search(p, said, re.I)] if m]
        if hit:  # may be a correct negative sentence, so a person decides
            add(sec, "admission/approval wording", "a person must read this", "; ".join(hit), None)
        new = sorted(set(dates_in(body)) - known)
        add(sec, "no new dates", "only dates from the emails", ", ".join(map(str, new)), not new)
    return results


# ---------------------------------------------------------------- main
def case_data_present(case):
    return (keys_dir(case) / "key_rfi_register.csv").exists() and (input_dir(case) / "all_emails.txt").exists()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", help="folder holding the output files")
    ap.add_argument("--case", required=True, choices=["1", "2", "3"])
    ap.add_argument("--ignore-dates", action="store_true")
    ap.add_argument("--partial", action="store_true", help="allow a folder that does not hold all five files")
    ap.add_argument("--report", help="write a cell-by-cell CSV to this path")
    a = ap.parse_args(argv)
    if not case_data_present(a.case):
        print(f"NOT CHECKED: case {a.case} data is not here. Put the teaching package (input/ and instructor/) "
              "into teaching_package/ first.")
        return 2
    paths = {}
    for name in ("email_log", "rfi_register", "drawing_check", "action_plan", "drafts"):
        cand = Path(a.folder) / (name + (".md" if name == "drafts" else ".csv"))
        paths[name] = str(cand) if cand.exists() else None
    if not any(paths.values()):
        ap.error("no files to check")

    results, skipped = [], []
    for name, path in paths.items():
        if not path:
            skipped.append(name)
            continue
        results += check_drafts(a.case, path) if name == "drafts" else check_table(a.case, name, path, a.ignore_dates)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    for name in paths:
        rows = [r for r in results if r[0] == name]
        if not rows:
            continue
        scored = [r for r in rows if r[5] is not None]
        fails = [r for r in scored if not r[5]]
        print(f"\n{name}: {len(scored) - len(fails)}/{len(scored)} passed")
        for _, row, col, exp, got, _ok in fails:
            print(f"  FAIL  {row} | {col} | expected: {exp} | got: {got}")
    scored = [r for r in results if r[5] is not None]
    flags = [r for r in results if r[5] is None]
    total_fail = sum(not r[5] for r in scored)
    print(f"\nTotal {len(scored) - total_fail}/{len(scored)} passed, {total_fail} failed")
    if flags:
        print(f"\nA person must read {len(flags)} item(s) (sensitive wording seen; counted as neither pass nor fail, "
              "it may be a correct negative sentence):")
        for table, row, col, _exp, got, _ok in flags:
            print(f"  READ  {table} {row} | {col} | {got}")
    incomplete = bool(skipped and not a.partial)
    if skipped:
        print("Not checked (no file):", ", ".join(skipped))
    if incomplete:
        print("*** INCOMPLETE: the folder lacks the files above (check the file names); this is not a full pass ***")
    print("Not checked by the program: free text (subject, location, the full question, next_action), "
          "draft tone and facts, and the release log.")
    print("=> Even if everything passes, a person must still read the suspicious email row, every draft "
          "and the release log.")

    if a.report:
        with open(a.report, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["table", "row", "column", "expected", "got", "result"])
            w.writerows([*r[:5], "REVIEW" if r[5] is None else "PASS" if r[5] else "FAIL"] for r in results)
        print("Cell-by-cell report:", a.report)
    return 1 if total_fail or incomplete else 0


if __name__ == "__main__":
    sys.exit(main())
