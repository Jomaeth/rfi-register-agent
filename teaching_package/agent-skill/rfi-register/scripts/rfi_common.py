"""Small shared helpers: reading CSV files, dates, drawing references and roles. Standard library only."""
import csv
import re
from datetime import date

MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
# letters, optional hyphenated letter groups, a hyphen or slash, digits: X-001, YZ-002, SK/001, STR-GA-1001.
# The separator is required so that a revision such as P2 is never read as a drawing.
DRAWING_NO = r"[A-Z]{1,5}(?:-[A-Z]{1,5})*[-/]\d{1,5}[A-Z]?"
REV_WITH_WORD = r"[\s,(\-:]*rev(?:ision)?\.?\s*([A-Z]?\d{1,2}|[A-Z])(?![A-Za-z0-9])\)?"
REV_BARE = r"\s*\(?(P\d{1,2}|[A-H])(?![A-Za-z0-9])\)?(?=\s*(?:[;,&/+]|and\b|$))"


def norm_head(h):
    return re.sub(r"[^a-z0-9]+", "_", (h or "").lower()).strip("_")


def read_csv(path):
    """Return (header, rows). Header names are normalised; blank lines are dropped."""
    for enc in ("utf-8-sig", "cp1252"):
        try:
            with open(path, newline="", encoding=enc) as f:
                rows = list(csv.reader(f))
            break
        except UnicodeDecodeError:
            continue
    else:
        raise SystemExit(f"Cannot read {path}")
    if not rows:
        return [], []
    head = [norm_head(h) for h in rows[0]]
    return head, [dict(zip(head, [c.strip() for c in r])) for r in rows[1:] if any(c.strip() for c in r)]


def write_csv(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=head, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def dates_in(text):
    """All dates written in a cell or paragraph (year defaults to 2026)."""
    found, t = [], text or ""

    def add(y, m, d):
        try:
            found.append(date(y, m, d))
        except ValueError:
            pass

    for y, m, d in re.findall(r"(20\d\d)-(\d{1,2})-(\d{1,2})", t):
        add(int(y), int(m), int(d))
    for a, b, y in re.findall(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\b", t):
        d, m = (int(a), int(b)) if int(b) <= 12 else (int(b), int(a))
        add(int(y), m, d)
    mon = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
    for d, m, y in re.findall(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?[ -]{mon}\.?(?:[ ,-]+(20\d\d|\d\d)(?![\d:]))?", t, re.I):
        add(int(y) + (2000 if len(y) == 2 else 0) if y else 2026, MONTHS[m.lower()], int(d))
    for m, d, y in re.findall(rf"\b{mon}\.? (\d{{1,2}})(?:st|nd|rd|th)?\b(?!:)(?:,? (20\d\d))?", t, re.I):
        add(int(y) if y else 2026, MONTHS[m.lower()], int(d))
    return found


def plain(v):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", (v or "").lower())).strip()


def parse_drawings(cell, known=()):
    """Read every drawing in a cell. Return ([(number, revision)], text that could not be read).

    Drawing numbers are searched through the whole cell, whatever separates them, so none is dropped
    silently. Anything that is not a number, its revision or a separator is returned for a person to check.
    """
    text = (cell or "").strip()
    if plain(text) in ("", "not stated", "none", "n a", "na"):
        return [], ""
    numbers = [re.escape(n) for n in sorted(known, key=len, reverse=True)] + [DRAWING_NO]
    found = list(re.finditer(rf"(?<![A-Za-z0-9])(?:{'|'.join(numbers)})(?![A-Za-z0-9])", text, re.I))
    items, rest, position = [], [], 0
    for i, match in enumerate(found):
        rest.append(text[position:match.start()])
        end = found[i + 1].start() if i + 1 < len(found) else len(text)
        tail = text[match.end():end]
        rev = re.match(REV_WITH_WORD, tail, re.I) or re.match(REV_BARE, tail + text[end:end + 1], re.I)
        items.append((match.group(0).upper(), rev.group(1).upper() if rev else ""))
        position = match.end() + (min(rev.end(), len(tail)) if rev else 0)
    rest.append(text[position:])
    leftover = " ".join(rest)
    if not re.sub(r"\band\b|[\s;,&/+().]", "", leftover, flags=re.I):
        leftover = ""
    return items, " ".join(leftover.split()).strip(" ;,&/+.")


def drawing_set(v):
    return set(parse_drawings(v)[0])


def role(v):
    p = plain(v)
    if p in ("supervising officer s representative", "supervising officers representative",
             "so s representative", "so representative"):
        return "sor"
    if p == "design consultant":
        return "design"
    return p
