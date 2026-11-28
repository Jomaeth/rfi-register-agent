"""[DET] One command that re-checks the repository and, when it is present, the teaching package.

  python tools/verify.py
Result: PASS (exit 0)       everything was checked and passed
        INCOMPLETE (exit 2) the code checks passed but the case data is not here, so no case was checked
        FAIL (exit 1)       something failed
No network, no installation.
"""
import contextlib
import io
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "teaching_package"
sys.path.insert(0, str(ROOT / "tools"))

import build_package  # noqa: E402
import check_register  # noqa: E402
import release_gate  # noqa: E402

CASE_NUMBERS = ["1", "2", "3"]
TEXT_SUFFIXES = {".md", ".txt", ".csv", ".json", ".py"}


def normalised(path):
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def case_data_here():
    """True / False; a half-present package counts as present so that the gaps show up as failures."""
    return build_package.CASES is not None or (PACKAGE / "instructor").exists() \
        or any((PACKAGE / f"case{n}").exists() for n in CASE_NUMBERS)


def step_skill_copies():
    with tempfile.TemporaryDirectory() as tmp:
        build_package.sync_skill(Path(tmp))
        made = [p.relative_to(tmp) for p in Path(tmp).rglob("*") if p.is_file()]
        bad = [f"{p} differs from tools/ or config/" for p in made
               if not (PACKAGE / p).exists() or normalised(PACKAGE / p) != normalised(Path(tmp) / p)]
    return bad, f"{len(made)} files"


def step_reproducible():
    if build_package.CASES is None:
        return ["teaching_package/instructor/source/case_data.py is missing"], "source missing"
    with tempfile.TemporaryDirectory() as tmp:
        build_package.build(Path(tmp))
        made = {p.relative_to(tmp) for p in Path(tmp).rglob("*") if p.is_file()}
        bad = [str(p) for p in sorted(made)
               if not (PACKAGE / p).exists() or normalised(PACKAGE / p) != normalised(Path(tmp) / p)]
        for n in CASE_NUMBERS:
            for sub in (f"case{n}/input", f"case{n}/expected_output", f"instructor/case{n}"):
                bad += [f"not produced by the build: {f.relative_to(PACKAGE)}" for f in (PACKAGE / sub).rglob("*")
                        if f.is_file() and f.relative_to(PACKAGE) not in made]
    return bad, f"{len(made)} generated files"


def step_case(n):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = check_register.main(["--case", n, str(PACKAGE / f"case{n}" / "expected_output")])
    total = re.search(r"合共 (\d+)/(\d+) 通過", out.getvalue())
    docs = [] if (PACKAGE / f"case{n}" / "CASE.md").exists() else [f"case{n}/CASE.md is missing"]
    bad = ([] if code == 0 else [out.getvalue()]) + docs
    return bad, f"{total.group(1)}/{total.group(2)} cells" if total else "no result"


def step_gate():
    base = PACKAGE / "case3" / "expected_output"
    if not (base / "release_log.csv").exists():
        return ["case3 release log is missing"], "missing"
    result = release_gate.status(base / "drafts.md", base / "release_log.csv")
    bad = [f"{d}: {text}" for d, text, _ in result if text != "WAITING - technical check"]
    return bad, f"{len(result)} drafts stopped, waiting for a person"


def step_tests():
    run = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", str(ROOT / "tests")],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT)
    count = re.search(r"Ran (\d+) tests?", run.stderr)
    return ([] if run.returncode == 0 else [run.stderr]), f"{count.group(1)} tests" if count else "no tests ran"


def step_content():
    """Fictitious-data rules: reserved e-mail domains only, no local absolute paths, no web links in inputs."""
    bad, files = [], 0
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT)
        if not path.is_file() or rel.parts[0] in (".git", "outputs", "input") or path.suffix not in TEXT_SUFFIXES \
                or any(part.startswith("MY_") for part in rel.parts):
            continue
        files += 1
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        for domain in re.findall(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)", text):
            if not (domain.endswith(".test") or domain == "example.com"):
                bad.append(f"{rel}: e-mail domain {domain}")
        if re.search(r"[A-Za-z]:\\(Users|Codes)\\|/Users/\w|/home/\w", text) and path.name != "verify.py":
            bad.append(f"{rel}: local absolute path")
        if "input" in rel.parts and re.search(r"https?://|www\.", text):
            bad.append(f"{rel}: web link in an input file")
    return bad, f"{files} text files scanned"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    here = case_data_here()
    case_steps = [("Package rebuilds identically", step_reproducible)]
    case_steps += [(f"Case {n}: expected output matches instructor key", lambda n=n: step_case(n))
                   for n in CASE_NUMBERS]
    case_steps += [("Case 3: release gate stops", step_gate)]
    steps = [("Agent skill copies match the tools", step_skill_copies),
             ("Unit tests (planted errors, release gate, portable skill)", step_tests),
             ("Data rules (e-mail domains, local paths, links in inputs)", step_content)]
    steps = case_steps + steps if here else steps

    failed = 0
    if not here:
        for name, _ in case_steps:
            print(f"[NOT RUN] {name}")
    for name, step in steps:
        bad, note = step()
        failed += bool(bad)
        print(f"[{'FAIL' if bad else 'PASS'}] {name} ({note})")
        for line in bad[:10]:
            print("       " + line.strip().replace("\n", "\n       "))

    if failed:
        print(f"\nVERIFY: FAIL ({failed} step(s) failed)")
        return 1
    if not here:
        print(f"\nVERIFY: INCOMPLETE - code checks passed ({len(steps)}/{len(steps)}), but NO CASE WAS CHECKED.")
        print("The demonstration data is not in Git. Copy case1/, case2/, case3/ and instructor/ from the")
        print("shared teaching package into teaching_package/ and run again.")
        print("案例資料不在 Git；請把教學包放入 teaching_package/ 後再執行。")
        return 2
    print(f"\nVERIFY: PASS ({len(steps)}/{len(steps)} steps)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
