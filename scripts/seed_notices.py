#!/usr/bin/env python3
"""Load the expected-notices JSON into NoticesTable so the API returns real-shaped data.
Run from the repo root:  python3 scripts/seed_notices.py            (use --dry-run first)
Needs boto3:  sudo pacman -S python-boto3
Safe to run again: same keys are overwritten, nothing is duplicated."""
import argparse
import json

CATEGORY = {"school_timing": "SCHOOL"}  # add more as categories grow (e.g. grap -> GRAP)


def build_items(rows):
    """Turn expected-JSON rows into DynamoDB items, adding reverse 'superseded_by' links."""
    superseded_by = {r["file_name"]: [] for r in rows}
    for r in rows:
        for s in r.get("supersedes") or []:
            target = s.get("file_name")
            if target in superseded_by:
                superseded_by[target].append(r["file_name"])
            else:
                print(f"warning: {r['file_name']} supersedes {target}, which is not in the file")
    items = []
    for r in rows:
        category = CATEGORY.get(r.get("category"), str(r.get("category") or "OTHER").upper())
        district = str(r.get("district") or "Delhi").title()
        issued = r.get("issued_on") or "0000-00-00"
        items.append({
            **r,
            "pk": f"{category}#{district}",
            "sk": f"{issued}#{r['file_name']}",
            "district": district,
            "superseded_by": superseded_by[r["file_name"]],
            "status": "published",
            "source_key": f"raw/{r['file_name']}.pdf",
            "seeded": True,
        })
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="data/samples/expected/expected_json.json")
    ap.add_argument("--stack", default="notice-radar")
    ap.add_argument("--region", default="ap-southeast-2")
    ap.add_argument("--dry-run", action="store_true", help="print what would be written")
    a = ap.parse_args()

    with open(a.file, encoding="utf-8") as f:
        items = build_items(json.load(f))
    for i in items:
        print(f"{i['pk']:16} {i['sk']:60} superseded_by={i['superseded_by']}")
    if a.dry_run:
        print(f"\nDry run: {len(items)} items, nothing written.")
        return

    import boto3
    cf = boto3.client("cloudformation", region_name=a.region)
    table_name = cf.describe_stack_resource(
        StackName=a.stack, LogicalResourceId="NoticesTable")["StackResourceDetail"]["PhysicalResourceId"]
    table = boto3.resource("dynamodb", region_name=a.region).Table(table_name)
    with table.batch_writer() as batch:
        for i in items:
            batch.put_item(Item=i)
    print(f"\nWrote {len(items)} items to {table_name}")


if __name__ == "__main__":
    main()
