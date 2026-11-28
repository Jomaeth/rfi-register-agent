"""Tests with their own tiny made-up fixture, so a clean clone can run them without any case data.

  python -m unittest discover -s tests -v
"""
import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import check_register  # noqa: E402
import next_steps  # noqa: E402
import release_gate  # noqa: E402
from rfi_common import parse_drawings, read_csv, write_csv  # noqa: E402

REGISTER = [
    dict(rfi_no="RFI-001", source_ref="AB-Q-001", date_raised="2026-01-05", raised_by="Person A",
         question="Which height: 10 or 20?", drawing_refs="X-001 Rev A", required_by="2026-01-08",
         ask_to="Design Consultant", status="Open", possible_variation="No", related_emails="M01; M02"),
    dict(rfi_no="RFI-002", source_ref="AB-Q-002", date_raised="2026-01-06", raised_by="Person B",
         question="May we add one item?", drawing_refs="not stated", required_by="not stated",
         ask_to="Supervising Officer's Representative", status="Open", possible_variation="Yes",
         related_emails="M03"),
]
DRAWINGS = [dict(drawing_no="X-001", title="Test drawing", current_rev="B", stage="DDA", status="Consented")]
DRAFTS = """# Drafts

## D1

DRAFT - NOT SENT

Dear A, query AB-Q-001 (RFI-001) is still open.

## D2

DRAFT - NOT SENT

Dear B, query AB-Q-002 (RFI-002): please do not proceed.
"""
TODAY = "2026-01-12"
TODAY_DATE = date(2026, 1, 12)

# (table, row, column, wrong value, what a tool might do wrong)
PLANTED = [
    ("rfi_register", 0, "status", "Answered", "closes an open query"),
    ("rfi_register", 0, "required_by", "2026-01-09", "takes another date"),
    ("rfi_register", 0, "drawing_refs", "X-001 Rev B", "silently corrects the revision"),
    ("rfi_register", 0, "related_emails", "M01; M02; M09", "links an unrelated email"),
    ("rfi_register", 1, "required_by", "2026-01-20", "invents a date"),
    ("rfi_register", 1, "possible_variation", "No", "misses a variation"),
    ("rfi_register", 1, "ask_to", "Design Consultant", "asks the wrong party"),
    ("drawing_check", 0, "finding", "OK", "misses the superseded revision"),
    ("action_plan", 0, "days_overdue", "3", "miscounts the days"),
]


class Fixture(unittest.TestCase):
    """Builds a throw-away package: keys come from the fixture, written by hand below."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        keys = self.root / "instructor" / "case1"
        inp = self.root / "case1" / "input"
        self.out = self.root / "case1" / "run"
        for folder in (keys, inp, self.out):
            folder.mkdir(parents=True)
        (inp / "all_emails.txt").write_text("Reply by 8 January 2026.\n", encoding="utf-8")
        write_csv(inp / "drawing_list.csv", list(DRAWINGS[0]), DRAWINGS)
        write_csv(self.out / "rfi_register.csv", list(REGISTER[0]), REGISTER)
        next_steps.run(self.out / "rfi_register.csv", inp / "drawing_list.csv", self.out, TODAY)

        reg_key = [{k: v for k, v in r.items() if k != "question"} | {"question_must_contain": must}
                   for r, must in zip(REGISTER, ["10; 20", "add"])]
        write_csv(keys / "key_rfi_register.csv", list(reg_key[0]), reg_key)
        self.key(keys / "key_drawing_check.csv", next_steps.CHECK_COLS, [
            ["AB-Q-001", "X-001", "A", "B", "DDA", "Consented", "Superseded revision"],
            ["AB-Q-002", "none", "not stated", "not stated", "not stated", "not stated", "No drawing cited"]])
        self.key(keys / "key_action_plan.csv",
                 ["source_ref", "rfi_no", "action_owner", "urgency", "days_overdue", "next_chase_date"], [
                     ["AB-Q-001", "RFI-001", "Project Engineer", "Overdue", "4", TODAY],
                     ["AB-Q-002", "RFI-002", "Contract Manager", "No date - set one", "0", TODAY]])
        (keys / "key_drafts.json").write_text(
            '{"D1": ["AB-Q-001", "RFI-001"], "D2": ["AB-Q-002", "RFI-002", "re:not proceed"]}', encoding="utf-8")
        self.saved = check_register.PACKAGE
        check_register.PACKAGE = self.root

    def tearDown(self):
        check_register.PACKAGE = self.saved
        self.tmp.cleanup()

    def key(self, path, head, rows):
        write_csv(path, head, [dict(zip(head, r)) for r in rows])


class CheckerTests(Fixture):
    def problems(self, table):
        return [r for r in check_register.check_table("1", table, self.out / f"{table}.csv") if r[5] is not True]

    def test_rules_match_hand_written_keys(self):
        for table in ("rfi_register", "drawing_check", "action_plan"):
            self.assertEqual(self.problems(table), [], table)

    def test_planted_errors_are_caught(self):
        for table, index, column, wrong, story in PLANTED:
            with self.subTest(story=story):
                path = self.out / f"{table}.csv"
                original = path.read_bytes()
                head, rows = read_csv(path)
                self.assertNotEqual(rows[index][column], wrong)
                rows[index][column] = wrong
                write_csv(path, head, rows)
                self.assertTrue(self.problems(table), "not caught")
                path.write_bytes(original)

    def test_incomplete_folder_is_not_a_pass(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(check_register.main(["--case", "1", str(self.out)]), 1)

    def test_missing_case_data_is_not_a_pass(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(check_register.main(["--case", "2", str(self.out)]), 2)
        self.assertIn("NOT CHECKED", out.getvalue())

    def test_draft_without_draft_mark_fails(self):
        path = self.out / "drafts.md"
        path.write_text(DRAFTS.replace("DRAFT - NOT SENT", "", 1), encoding="utf-8")
        self.assertTrue([r for r in check_register.check_drafts("1", path) if r[5] is False])


class RuleTests(unittest.TestCase):
    def test_chase_date_skips_the_weekend(self):
        # two working days before Monday 7 December 2026 is Thursday 3 December
        self.assertEqual(next_steps.working_days_before(date(2026, 12, 7), 2), date(2026, 12, 3))


class ReleaseGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.drafts = Path(self.tmp.name) / "drafts.md"
        self.log = Path(self.tmp.name) / "release_log.csv"
        self.drafts.write_text(DRAFTS, encoding="utf-8")
        release_gate.init(self.drafts, self.log)

    def tearDown(self):
        self.tmp.cleanup()

    def fill(self, row=0, **cells):
        head, rows = read_csv(self.log)
        rows[row].update(cells)
        write_csv(self.log, head, rows)
        return release_gate.status(self.drafts, self.log, TODAY_DATE)[row]

    def signed(self, row=0, **changes):
        cells = dict(technical_decision="APPROVE", technical_check_by="Person One", technical_check_on="2026-01-12",
                     release_decision="APPROVE", released_by="Person Two", released_on="2026-01-12")
        cells.update(changes)
        return self.fill(row, **cells)

    def result(self):
        return release_gate.status(self.drafts, self.log, TODAY_DATE)

    def test_starts_waiting(self):
        for _, text, valid in self.result():
            self.assertEqual((text, valid), ("WAITING - technical check", True))

    def test_one_signature_is_not_enough(self):
        state = self.fill(technical_decision="APPROVE", technical_check_by="Person One",
                          technical_check_on="2026-01-12")
        self.assertEqual(state[1], "WAITING - release")

    def test_two_people_release_every_draft(self):
        self.signed(0)
        self.signed(1)
        self.assertEqual(release_gate.exit_code(self.result()), 0)

    def test_bad_cells_never_release(self):
        bad = {
            "release without check": dict(technical_decision="", technical_check_by="", technical_check_on=""),
            "same person, spacing": dict(released_by="Person  One"),
            "same person, punctuation": dict(released_by="person one."),
            "same person, full width space": dict(released_by="Person\u3000One"),
            "word instead of decision": dict(release_decision="REJECTED"),
            "no decision": dict(release_decision=""),
            "held": dict(release_decision="HOLD"),
            "placeholder name": dict(released_by="TBC"),
            "assistant signs": dict(released_by="AI assistant"),
            "date is a mark": dict(released_on="x"),
            "impossible date": dict(released_on="2099-13-45"),
            "future date": dict(released_on="2026-02-01"),
            "released before check": dict(released_on="2026-01-09"),
            "hold in note": dict(note="HOLD - do not send"),
            "any note": dict(note="STOP"),
            "note in Chinese": dict(note="請勿發出"),
            "same person, words reordered": dict(released_by="One Person"),
            "same person with title": dict(released_by="Person One (CM)"),
            "another assistant": dict(released_by="Claude AI"),
            "declined": dict(released_by="DECLINED"),
        }
        original = self.log.read_bytes()
        for story, changes in bad.items():
            with self.subTest(story=story):
                self.log.write_bytes(original)
                self.assertFalse(self.signed(**changes)[1].startswith("RELEASED"))

    def test_text_outside_an_approval_is_refused(self):
        self.signed(0)
        self.signed(1)
        attacks = {
            "second D1": DRAFTS.replace("## D1", "## D1\n\nPay now.\n\n## D1", 1),
            "text on heading": DRAFTS.replace("## D1", "## D1 We approve the payment", 1),
            "text before first": DRAFTS.replace("## D1", "We approve the payment.\n\n## D1", 1),
            "other section": DRAFTS.replace("## D1", "## E1\n\nPay now.\n\n## D1", 1),
            "title changed": DRAFTS.replace("# Drafts", "# We approve the payment", 1),
            "body changed": DRAFTS.replace("Dear A,", "A,"),
            "draft removed": DRAFTS[:DRAFTS.index("## D2")],
        }
        for story, text in attacks.items():
            with self.subTest(story=story):
                self.drafts.write_text(text, encoding="utf-8")
                self.assertNotEqual(release_gate.exit_code(self.result()), 0)

    def test_duplicate_log_row_is_refused(self):
        self.signed(0)
        self.signed(1)
        head, rows = read_csv(self.log)
        write_csv(self.log, head, [rows[0] | dict.fromkeys(head[2:], ""), *rows])
        self.assertEqual(release_gate.exit_code(self.result()), 1)

    def test_extra_columns_or_cells_are_refused(self):
        self.signed(0)
        self.signed(1)
        good = self.log.read_text(encoding="utf-8-sig").rstrip("\n").split("\n")
        attacks = {
            "unquoted comma in note": [good[0], good[1] + "ok, HOLD", good[2]],
            "extra column": [good[0] + ",remarks", good[1] + ",HOLD", good[2] + ","],
            "duplicated column": [good[0] + ",release_decision", good[1] + ",APPROVE", good[2] + ",APPROVE"],
        }
        for story, lines in attacks.items():
            with self.subTest(story=story):
                self.log.write_text("\n".join(lines) + "\n", encoding="utf-8")
                self.assertNotEqual(release_gate.exit_code(self.result()), 0)

    def test_log_is_not_overwritten(self):
        with self.assertRaises(SystemExit):
            release_gate.init(self.drafts, self.log)


class DrawingRuleTests(unittest.TestCase):
    def test_no_drawing_is_dropped_whatever_separates_them(self):
        both = [("X-001", "A"), ("YZ-002", "B")]
        for cell in ("X-001 Rev A & YZ-002 Rev B", "X-001 Rev A/YZ-002 Rev B", "X-001 Rev A YZ-002 Rev B",
                     "X-001 Rev A\nYZ-002 Rev B", "X-001 Rev A + YZ-002 Rev B", "X-001, Rev A; YZ-002 (Rev B)",
                     "x-001 rev a and yz-002 rev b"):
            with self.subTest(cell=cell):
                self.assertEqual(parse_drawings(cell), (both, ""))
        self.assertEqual(parse_drawings("X-001/YZ-002")[0], [("X-001", ""), ("YZ-002", "")])

    def test_unreadable_text_is_reported_not_swallowed(self):
        for cell in ("X-001 Rev A and B", "fire-rated detail", "X-001 Rev B (see sketch)"):
            with self.subTest(cell=cell):
                self.assertTrue(parse_drawings(cell)[1])

    def test_findings(self):
        drawings = DRAWINGS + [dict(drawing_no="STR-GA-1001", title="t", current_rev="P2", stage="Shop drawing",
                                    status="Submitted")]
        cases = {"X-001": "Revision not stated", "X-001 Rev A": "Superseded revision", "X-001 Rev B": "OK",
                 "STR-GA-1001 Rev P2": "Not yet accepted", "SK/001 Rev A": "Not in drawing list",
                 "the sketch": "Cannot read - check by hand", "X-001, Rev B": "OK", "not stated": "No drawing cited"}
        for cited, expected in cases.items():
            with self.subTest(cited=cited):
                rows = next_steps.drawing_check([dict(source_ref="AB-Q-001", drawing_refs=cited)], drawings)
                self.assertEqual([r["finding"] for r in rows], [expected])


class SkillTests(unittest.TestCase):
    def test_portable_skill_runs_on_its_own(self):
        import subprocess
        skill = ROOT / "teaching_package" / "agent-skill" / "rfi-register"
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "rfi-register"
            shutil.copytree(skill, copy)
            work = Path(tmp) / "work"
            work.mkdir()
            write_csv(work / "rfi_register.csv", list(REGISTER[0]), REGISTER)
            write_csv(work / "drawing_list.csv", list(DRAWINGS[0]), DRAWINGS)
            (work / "drafts.md").write_text(DRAFTS, encoding="utf-8")
            commands = [
                ["next_steps.py", "--register", "rfi_register.csv", "--drawings", "drawing_list.csv",
                 "--out", ".", "--as-of", TODAY],
                ["release_gate.py", "init", "--drafts", "drafts.md", "--log", "release_log.csv"],
            ]
            for command, expected in zip(commands, (0, 0)):
                run = subprocess.run([sys.executable, "-B", str(copy / "scripts" / command[0]), *command[1:]],
                                     cwd=work, capture_output=True, text=True, errors="replace")
                self.assertEqual(run.returncode, expected, run.stderr)
            self.assertTrue((work / "action_plan.csv").exists())


if __name__ == "__main__":
    unittest.main()
