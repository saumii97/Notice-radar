"""Rules-based extraction for Delhi school circulars.
Works on the PDF text layer, so it needs no Textract or Bedrock.
Output follows the schema of data/samples/expected/expected_json.json."""
import io
import re
from datetime import date

MON3 = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
_MON = "|".join(MON3)
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
ORDER = ["Nursery", "KG"] + ROMAN

# EDIT HERE: (topic, action, lowercase regex). First match wins.
# Check the names against your expected JSON (see scripts/eval_extraction.py output).
TOPIC_RULES = [
    ("winter_break", "break", r"winter\s+(?:vacation|break|holiday)"),
    ("resumption_physical_classes", "resumed",
     r"resum\w*\s+(?:of\s+)?(?:the\s+)?physical|physical\s+classes?\s+(?:shall\s+|will\s+|may\s+)?(?:be\s+)?resum|revok|withdrawn"),
    ("hybrid_classes", "hybrid", r"hybrid\s+mode"),
    ("pollution_closure", "physical_classes_stopped",
     r"discontinu\w*\s+(?:the\s+)?physical|closure\s+of\s+schools|physical\s+classes?\s+(?:be\s+|are\s+)?(?:suspended|stopped|closed)"),
]
# Topics in one group replace each other (a school is in exactly one 'mode' at a time).
GROUP = {"winter_break": "break", "pollution_closure": "mode", "hybrid_classes": "mode",
         "resumption_physical_classes": "mode"}
MODE_WINDOW_DAYS = 90  # a mode notice only replaces mode notices issued within this many days before it
# OCR often reads 'till' as 'til1' or 'tiII', so allow look-alike letters
OPEN_RE = re.compile(r"(?:t[il1]{2,3}|until)\s+further|(?:t[il1]{2,3}|until)\s+(?:revoked|withdrawn|revised)", re.I)
REVIEW_BELOW = 0.7


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


# ---------- PDF -> pages ----------
def pdf_to_pages(data):
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
    except Exception:
        return []
    pages = []
    for p in reader.pages:
        try:
            pages.append(p.extract_text() or "")
        except Exception:
            pages.append("")
    return pages


# ---------- dates ----------
def _mk(d, m, y):
    try:
        y = int(y)
        y = y + 2000 if y < 100 else y
        return date(y, int(m), int(d))
    except (ValueError, TypeError):
        return None


def _mon(s):
    return MON3.index(s[:3].lower()) + 1


_HEADER = re.compile(r"Dated\s*:?\s*(\d{1,2})\s*[./-]\s*(\d{1,2})\s*[./-]\s*(\d{4}|\d{2})\b", re.I)
_FNAME = re.compile(r"(\d{2})-(\d{2})-(\d{2})(?!\d)")
_DATE_TXT = re.compile(rf"(\d{{1,2}})(?:st|nd|rd|th)?[\s,]+(?:of\s+)?({_MON})[a-z]*[\s,.]*(\d{{4}})", re.I)
_DATE_NUM = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4}|\d{2})\b")
_RANGE_TXT = re.compile(
    rf"(\d{{1,2}})(?:st|nd|rd|th)?\s*(?:({_MON})[a-z]*)?[\s,]*(\d{{4}})?\s*(?:to|till|until|through|-|–)\s*"
    rf"(\d{{1,2}})(?:st|nd|rd|th)?\s*({_MON})[a-z]*[\s,.]*(\d{{4}})", re.I)
_RANGE_NUM = re.compile(
    r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4}|\d{2})\s*(?:to|till|until|through|-|–)\s*(\d{1,2})[./-](\d{1,2})[./-](\d{4}|\d{2})\b", re.I)


def _header_date(flat):
    m = _HEADER.search(flat)
    return _mk(m.group(1), m.group(2), m.group(3)) if m else None


def _filename_date(name):
    m = _FNAME.search(name or "")
    return _mk(m.group(1), m.group(2), m.group(3)) if m else None


def _all_ranges(flat):
    """Every 'D to D Month YYYY' (or numeric) date range in the text, in text order."""
    found = []
    for m in _RANGE_TXT.finditer(flat):
        d1, m1, y1, d2, m2, y2 = m.groups()
        m1 = _mon(m1) if m1 else _mon(m2)
        m2 = _mon(m2)
        y2 = int(y2)
        y1 = int(y1) if y1 else (y2 - 1 if m1 > m2 else y2)
        a, b = _mk(d1, m1, y1), _mk(d2, m2, y2)
        if a and b and a <= b:
            found.append((m.start(), a, b))
    for m in _RANGE_NUM.finditer(flat):
        a, b = _mk(*m.group(1, 2, 3)), _mk(*m.group(4, 5, 6))
        if a and b and a <= b:
            found.append((m.start(), a, b))
    found.sort(key=lambda t: t[0])
    return [(a, b) for _, a, b in found]


def _range_dates(flat, issued=None, strict=False):
    """First date range starting on/after the issue date (strict: only those; else fall back to the first)."""
    found = _all_ranges(flat)
    if not found:
        return None
    for a, b in found:
        if issued and a >= issued:
            return a, b
    return None if strict else found[0]


def _break_dates(flat, issued, prefer_short=False):
    """Winter break dates: look right after the words 'winter vacation/break'.
    A rescheduling notice names the old and the new dates; the new break is the shorter one."""
    clean = re.sub(r"\([^)]*\)", " ", flat)  # drop '(Monday)' style remarks between the dates
    cands = []
    for m in re.finditer(r"winter\s+(?:vacation|break|holiday)s?", clean, re.I):
        for a, b in _all_ranges(clean[m.start(): m.start() + 220]):
            if (not issued or a >= issued) and (a, b) not in cands:
                cands.append((a, b))
    if cands:
        return min(cands, key=lambda r: (r[1] - r[0]).days) if prefer_short else cands[0]
    return _range_dates(clean, issued)


def _dates_in(sentence):
    found = []
    for m in _DATE_TXT.finditer(sentence):
        d = _mk(m.group(1), _mon(m.group(2)), m.group(3))
        if d:
            found.append((m.start(), d))
    for m in _DATE_NUM.finditer(sentence):
        d = _mk(*m.groups())
        if d:
            found.append((m.start(), d))
    return [d for _, d in sorted(found)]


# ---------- classes ----------
def _cls(tok):
    t = tok.strip().lower()
    if t == "nursery":
        return "Nursery"
    if t == "kg":
        return "KG"
    if t.isdigit():
        n = int(t)
        return ROMAN[n - 1] if 1 <= n <= 12 else None
    t = t.upper()
    return t if t in ROMAN else None


_EXCLUDE = re.compile(r"except|excluding|other than|apart from|barring|exempt", re.I)
_T = r"(nursery|kg|[ivx]{1,4}|\d{1,2})"
_RN = re.compile(rf"\b(nursery|kg)\s*(?:to|-|–|till|through)\s*(?:class(?:es)?\s*)?{_T}\b", re.I)
_RC = re.compile(rf"\bclass(?:es)?\s*([ivx]{{1,4}}|\d{{1,2}})\s*(?:to|-|–|till|through)\s*(?:class(?:es)?\s*)?{_T}\b", re.I)
_UP = re.compile(rf"\bup\s*to\s+class(?:es)?\s*{_T}\b", re.I)
_ONE = re.compile(r"\bclass(?:es)?\s*([ivx]{1,4}|\d{1,2})\b", re.I)


def parse_classes(flat):
    out, text = set(), flat
    for pat, kind in ((_RN, "range"), (_RC, "range"), (_UP, "upto"), (_ONE, "one")):
        for m in list(pat.finditer(text)):
            if _EXCLUDE.search(text[max(0, m.start() - 40):m.start()]):
                text = text[:m.start()] + " " * (m.end() - m.start()) + text[m.end():]
                continue
            if kind == "range":
                a, b = _cls(m.group(1)), _cls(m.group(2))
            elif kind == "upto":
                a, b = "Nursery", _cls(m.group(1))
            else:
                a = b = _cls(m.group(1))
            if a and b and ORDER.index(a) <= ORDER.index(b):
                out.add((a, b))
            text = text[:m.start()] + " " * (m.end() - m.start()) + text[m.end():]
    return [{"from": a, "to": b} for a, b in sorted(out, key=lambda r: (ORDER.index(r[0]), ORDER.index(r[1])))]


# ---------- main extraction ----------
_ABBR = re.compile(r"\b(Govt|Dept|Dr|Sh|Smt|Ms|Mr|Mrs|No|Nos|Sr|Jr|Ref|Addl|Dte)\.")
_STRONG = re.compile(r"\bdirected\b|\bhereby\b|\bshall\b|\binstruct\w*", re.I)
_WEAK = re.compile(r"\bdecided\b|\bapproved\b|\bresum\w*", re.I)


def _fold(s):
    return norm(_ABBR.sub(r"\1", s or ""))


def _sentences(flat):
    return re.split(r"(?<=[.!?])\s+(?=[A-Z(])", _fold(flat))


def _pick_sentence(flat, pattern):
    hits = [s for s in _sentences(flat) if re.search(pattern, s.lower())]
    if not hits:
        return None
    return next((s for s in hits if _STRONG.search(s)), next((s for s in hits if _WEAK.search(s)), hits[0]))


def extract_notice(pages, file_name):
    text = "\n".join(pages)
    flat = norm(text)
    conf, reasons = 1.0, []
    if len(flat) < 200:
        conf -= 0.5
        reasons.append("very little text (scan without a text layer?)")

    f_date, t_date = _filename_date(file_name), _header_date(flat)
    issued = f_date or t_date
    if f_date and t_date and f_date != t_date:
        conf -= 0.2
        reasons.append("date in file name differs from the date in the text")
    if not issued:
        conf -= 0.5
        reasons.append("no issue date found")

    topic = action = pattern = None
    low = flat.lower()
    for t, a, p in TOPIC_RULES:
        if re.search(p, low):
            topic, action, pattern = t, a, p
            break
    if not topic:
        conf -= 0.5
        reasons.append("topic not recognised")

    sentence = _pick_sentence(flat, pattern) if pattern else None

    classes = (parse_classes(sentence) if sentence else []) or parse_classes(flat)
    if not classes and topic in ("winter_break", "resumption_physical_classes", "hybrid_classes"):
        classes = [{"from": "Nursery", "to": "XII"}]  # notices for everyone rarely list classes
    elif not classes:
        conf -= 0.3
        reasons.append("no class range found")
    if topic in ("hybrid_classes", "resumption_physical_classes") and classes and classes[0]["from"] not in ("Nursery", "KG"):
        classes = [{"from": "Nursery", "to": "XII"}]
        conf -= 0.1
        reasons.append("class range unclear, assumed all classes")
    if action == "physical_classes_stopped" and classes and classes[0]["from"] != "Nursery":
        conf -= 0.35
        reasons.append("extends an earlier closure: check the class range")

    open_ended = bool(OPEN_RE.search(flat))
    eff_from = eff_to = None
    if topic == "winter_break":
        resched = bool(re.search(r"reschedul|revis|curtail|shorten|cut short", file_name + " " + flat[:400], re.I))
        rng = _break_dates(flat, issued, resched)
        if rng:
            eff_from, eff_to = rng
        else:
            conf -= 0.3
            reasons.append("break dates not found")
    elif topic:
        rng = _range_dates(sentence) if sentence else None
        if rng:
            eff_from, eff_to = rng
        else:
            ds = _dates_in(sentence) if sentence else []
            eff_from = ds[0] if ds else issued
        if action == "physical_classes_stopped" and not eff_to:
            open_ended = True
    if topic in ("winter_break", "resumption_physical_classes"):
        open_ended = False

    page = None
    if sentence:
        key = sentence[:50].lower()
        for i, p in enumerate(pages, 1):
            if key and key in _fold(p).lower():
                page = i
                break

    iso = lambda d: d.isoformat() if d else None
    return {
        "file_name": file_name,
        "category": "school_timing",
        "district": "DELHI",
        "topic": topic,
        "action": action,
        "class_ranges": classes,
        "rule": (sentence or flat[:200])[:240],
        "issued_on": iso(issued),
        "effective_from": iso(eff_from),
        "effective_to": iso(eff_to),
        "open_ended": open_ended,
        "supersedes": [],
        "source_page": page,
        "language": "Hindi" if re.search(r"[\u0900-\u097F]", flat) else "English",
        "confidence": round(max(conf, 0.0), 2),
        "review_reasons": reasons,
        "extraction": "rules",
    }


# ---------- change detection ----------
def _span(n):
    a = date.fromisoformat(n["effective_from"] or n["issued_on"])
    if n.get("effective_to"):
        b = date.fromisoformat(n["effective_to"])
    elif n.get("open_ended"):
        b = date.max
    else:
        b = a
    return a, b


def _classes_overlap(x, y):
    for r in x.get("class_ranges") or []:
        for s in y.get("class_ranges") or []:
            if ORDER.index(r["from"]) <= ORDER.index(s["to"]) and ORDER.index(s["from"]) <= ORDER.index(r["to"]):
                return True
    return False


def supersedes(newer, older):
    """True if 'newer' replaces 'older'.
    break group: same topic, later issue date, overlapping dates and classes.
    mode group (closure / hybrid / resumption): later issue date within MODE_WINDOW_DAYS, overlapping classes."""
    g = GROUP.get(newer.get("topic"))
    if not g or g != GROUP.get(older.get("topic")):
        return False
    if not (newer.get("issued_on") and older.get("issued_on") and newer["issued_on"] > older["issued_on"]):
        return False
    try:
        gap = (date.fromisoformat(newer["issued_on"]) - date.fromisoformat(older["issued_on"])).days
        if g == "mode":
            return gap <= MODE_WINDOW_DAYS and _classes_overlap(newer, older)
        (a1, b1), (a2, b2) = _span(newer), _span(older)
    except (ValueError, TypeError):
        return False
    return a1 <= b2 and a2 <= b1 and _classes_overlap(newer, older)


def _already_replaced(items, newer, older):
    """True if some notice issued in between already replaced 'older' (mode group only)."""
    if GROUP.get(newer.get("topic")) != "mode":
        return False
    return any(m is not newer and m is not older and supersedes(newer, m) and supersedes(m, older) for m in items)


def relink(items):
    """Return {file_name: (supersedes[{file_name, basis}], superseded_by[file_name])} for a list of notices.
    Existing links are kept (union), so hand-made links are never lost."""
    res = {}
    for n in items:
        sup = {s["file_name"]: s.get("basis", "overlap") for s in (n.get("supersedes") or [])}
        by = set(n.get("superseded_by") or [])
        for o in items:
            if o["file_name"] == n["file_name"]:
                continue
            if supersedes(n, o) and not _already_replaced(items, n, o):
                sup.setdefault(o["file_name"], "overlap")
            if supersedes(o, n) and not _already_replaced(items, o, n):
                by.add(o["file_name"])
        res[n["file_name"]] = ([{"file_name": k, "basis": v} for k, v in sorted(sup.items())], sorted(by))
    return res
