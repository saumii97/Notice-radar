"""Change detection for Notice Radar.

A new circular supersedes older ones when ALL of these hold:
  - same topic group (e.g. closure / hybrid / resumption all "class_mode")
  - the old one is still active for at least one class the new one covers
  - the old one's date range includes the new one's effective_from
  - the new one was issued later
Partial overlap only removes the overlapping classes from the old record
(e.g. hybrid for Nursery-V only takes Nursery-V away from the "all classes"
resumption order). Nothing is ever deleted: every change is logged in `history`.

Circulars listed under `supersedes` with basis "explicit" are always fully
superseded, even if the logic above would not catch them.
"""
import json
import sys
from datetime import date

CLASS_ORDER = ["Nursery", "KG", "I", "II", "III", "IV", "V", "VI", "VII",
               "VIII", "IX", "X", "XI", "XII"]

# Topics that interact with each other. A break only replaces another break.
TOPIC_GROUP = {
    "winter_break": "winter_break",
    "pollution_closure": "class_mode",
    "hybrid_classes": "class_mode",
    "resumption_physical_classes": "class_mode",
}


def expand_classes(class_ranges):
    """[{'from': 'Nursery', 'to': 'V'}, ...] -> {'Nursery', 'KG', 'I', ...}"""
    out = set()
    for r in class_ranges:
        a, b = CLASS_ORDER.index(r["from"]), CLASS_ORDER.index(r["to"])
        out.update(CLASS_ORDER[a:b + 1])
    return out


def to_date(s):
    return date.fromisoformat(s) if s else None


def group_of(rec):
    return TOPIC_GROUP.get(rec["topic"], rec["topic"])


def covers_date(old, d):
    """Is `old` in force on date d? An empty effective_to means open-ended."""
    start, end = to_date(old["effective_from"]), to_date(old["effective_to"])
    return start <= d and (end is None or d <= end)


def add_circular(store, new):
    """Add one extracted circular to the store (dict: file_name -> record).

    Returns a list of change messages, so the demo can show what happened.
    """
    changes = []
    if new["file_name"] in store:
        return [f"skipped {new['file_name']}: already stored"]

    rec = dict(new)
    rec["status"] = "active"
    rec["active_classes"] = sorted(expand_classes(new["class_ranges"]),
                                   key=CLASS_ORDER.index)
    rec["superseded_by"] = []
    rec["history"] = [f"added {new['issued_on']}"]
    new_classes = set(rec["active_classes"])
    new_start = to_date(new["effective_from"])
    explicit = {s["file_name"] for s in new.get("supersedes", [])
                if s.get("basis") == "explicit"}

    for old in store.values():
        if old["status"] == "superseded":
            continue
        if old["issued_on"] > new["issued_on"]:
            continue  # only newer circulars can replace older ones

        if old["file_name"] in explicit:
            old["active_classes"] = []
            note = "explicitly revoked"
        else:
            if group_of(old) != group_of(new):
                continue
            overlap = new_classes & set(old["active_classes"])
            if not overlap or not covers_date(old, new_start):
                continue
            old["active_classes"] = [c for c in old["active_classes"]
                                     if c not in overlap]
            note = "overlaps on " + ", ".join(
                sorted(overlap, key=CLASS_ORDER.index))

        old["superseded_by"].append(new["file_name"])
        old["history"].append(f"{note} by {new['file_name']}")
        if not old["active_classes"]:
            old["status"] = "superseded"
            changes.append(f"{old['file_name']} -> superseded by "
                           f"{new['file_name']} ({note})")
        else:
            changes.append(f"{old['file_name']} still active for "
                           f"{', '.join(old['active_classes'])} "
                           f"({new['file_name']} {note})")

    store[rec["file_name"]] = rec
    return changes


def load_in_order(circulars):
    """Process circulars oldest first, as they would arrive over time."""
    store = {}
    for c in sorted(circulars, key=lambda c: (c["issued_on"], c["effective_from"])):
        for line in add_circular(store, c):
            print("  ", line)
    return store


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/expected/expected_json.json"
    with open(path, encoding="utf-8") as f:
        circulars = json.load(f)
    store = load_in_order(circulars)
    print("\nFinal state:")
    for rec in sorted(store.values(), key=lambda r: r["issued_on"]):
        classes = rec["active_classes"]
        shown = f"{classes[0]}-{classes[-1]}" if classes else "-"
        print(f"  {rec['status']:<11} {rec['file_name']:<45} classes: {shown}")
