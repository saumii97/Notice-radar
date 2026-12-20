"""S3 PDF -> text layer (Textract only if there is none) -> rules -> DynamoDB, with change detection."""
import hashlib
import json
import os
import time
import urllib.parse
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key

import rules

s3 = boto3.client("s3")
textract = boto3.client("textract")
ddb = boto3.resource("dynamodb")
docs_t = ddb.Table(os.environ["DOCS_TABLE"])
notices_t = ddb.Table(os.environ["NOTICES_TABLE"])
MIN_TEXT = 200  # fewer characters than this = probably a scan, try Textract


def textract_pages(bucket, key):
    """OCR for scans. Returns None when Textract is blocked or fails, so the notice goes to review."""
    try:
        job = textract.start_document_text_detection(
            DocumentLocation={"S3Object": {"Bucket": bucket, "Name": key}})["JobId"]
        while True:
            r = textract.get_document_text_detection(JobId=job)
            if r["JobStatus"] != "IN_PROGRESS":
                break
            time.sleep(3)
        if r["JobStatus"] != "SUCCEEDED":
            return None
        pages = {}
        while True:
            for b in r["Blocks"]:
                if b["BlockType"] == "LINE":
                    pages.setdefault(b.get("Page", 1), []).append(b["Text"])
            if not r.get("NextToken"):
                break
            r = textract.get_document_text_detection(JobId=job, NextToken=r["NextToken"])
        return ["\n".join(v) for _, v in sorted(pages.items())]
    except Exception as e:  # blocked by the account, not allowed, timeout...
        print("Textract unavailable:", e)
        return None


def to_ddb(item):
    return json.loads(json.dumps(item), parse_float=Decimal)


def handler(event, _ctx):
    for rec in event["Records"]:
        bucket = rec["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(rec["s3"]["object"]["key"])
        body = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
        sha = hashlib.sha256(body).hexdigest()
        if "Item" in docs_t.get_item(Key={"pk": sha}):
            print("duplicate, skipping", key)
            continue

        name = key.rsplit("/", 1)[-1]
        name = name[:-4] if name.lower().endswith(".pdf") else name
        pages = rules.pdf_to_pages(body)
        if len("".join(pages).strip()) < MIN_TEXT:
            pages = textract_pages(bucket, key) or pages

        item = rules.extract_notice(pages, name)
        published = item["confidence"] >= rules.REVIEW_BELOW
        pk = "SCHOOL#Delhi"
        item.update({"pk": pk, "sk": f"{item['issued_on'] or '0000-00-00'}#{name}",
                     "status": "published" if published else "needs_review",
                     "source_key": key, "doc_hash": sha, "superseded_by": []})
        notices_t.put_item(Item=to_ddb(item))
        docs_t.put_item(Item={"pk": sha, "source_key": key, "notice_pk": pk, "notice_sk": item["sk"]})

        # change detection over everything stored for this topic key (last Lambda to finish sees all)
        rows, kw = [], {"KeyConditionExpression": Key("pk").eq(pk)}
        while True:
            page = notices_t.query(**kw)
            rows += page["Items"]
            if "LastEvaluatedKey" not in page:
                break
            kw["ExclusiveStartKey"] = page["LastEvaluatedKey"]
        plain = json.loads(json.dumps(rows, default=lambda o: float(o) if isinstance(o, Decimal) else str(o)))
        links = rules.relink(plain)
        for r, old in zip(rows, plain):
            sup, by = links[r["file_name"]]
            if sup != (old.get("supersedes") or []) or by != sorted(old.get("superseded_by") or []):
                notices_t.update_item(
                    Key={"pk": r["pk"], "sk": r["sk"]},
                    UpdateExpression="SET supersedes = :s, superseded_by = :b",
                    ExpressionAttributeValues={":s": sup, ":b": by})
        print(f"{name}: topic={item['topic']} confidence={item['confidence']} status={item['status']}")
    return {"ok": True}
