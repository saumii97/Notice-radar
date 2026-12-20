#!/usr/bin/env python3
"""Run the rules extractor on every PDF in data/samples and compare with expected_json.json.
Local and free: no AWS needed. Needs pypdf:  sudo pacman -S python-pypdf
Usage (repo root):  python3 scripts/eval_extraction.py [-v]"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend", "extract"))
import rules  # noqa: E402

FIELDS = ["topic", "action", "class_ranges", "issued_on", "effective_from", "effective_to", "open_ended", "supersedes"]


def comparable(item, field):
    v = item.get(field)
    if field == "supersedes":
        return sorted(s["file_name"] for s in v or [])
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="data/samples")
    ap.add_argument("--expected", default="data/samples/expected/expected_json.json")
    ap.add_argument("-v", action="store_true", help="also print the extracted rule text")
    a = ap.parse_args()

    expected = {r["file_name"]: r for r in json.load(open(a.expected, encoding="utf-8"))}
    items = []
    for path in sorted(glob.glob(os.path.join(a.dir, "*.pdf"))):
        name = os.path.basename(path)[:-4]
        pages = rules.pdf_to_pages(open(path, "rb").read())
        items.append(rules.extract_notice(pages, name))
    links = rules.relink(items)
    for it in items:
        it["supersedes"], it["superseded_by"] = links[it["file_name"]]

    hit = {f: 0 for f in FIELDS}
    total = 0
    for it in items:
        exp = expected.get(it["file_name"])
        print(f"\n{it['file_name']}  confidence={it['confidence']}", "REVIEW" if it["confidence"] < rules.REVIEW_BELOW else "")
        for why in it["review_reasons"]:
            print("   note:", why)
        if not exp:
            print("   (not in expected JSON)")
            continue
        total += 1
        for f in FIELDS:
            got, want = comparable(it, f), comparable(exp, f)
            if got == want:
                hit[f] += 1
            else:
                print(f"   X {f}: got {got}  expected {want}")
        if a.v:
            print("   rule:", it["rule"])
    pdfs = {i["file_name"] for i in items}
    only_pdf, only_key = sorted(pdfs - set(expected)), sorted(set(expected) - pdfs)
    if only_pdf or only_key:
        print("\nNAME MISMATCH between PDFs and the answer key (rename so they match):")
        for n in only_pdf:
            print("   PDF without key entry:", n)
        for n in only_key:
            print("   key entry without PDF:", n)
    print("\nField accuracy over", total, "files")
    for f in FIELDS:
        print(f"  {f:16} {hit[f]}/{total}")


if __name__ == "__main__":
    main()
