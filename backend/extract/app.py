"""S3 PDF -> Textract OCR -> Bedrock structured JSON -> DynamoDB (versioned)."""
import hashlib, json, os, re, time, urllib.parse
from decimal import Decimal

import boto3

s3 = boto3.client("s3")
textract = boto3.client("textract")
bedrock = boto3.client("bedrock-runtime")
ddb = boto3.resource("dynamodb")
docs_t = ddb.Table(os.environ["DOCS_TABLE"])
notices_t = ddb.Table(os.environ["NOTICES_TABLE"])
MODEL_ID = os.environ["BEDROCK_MODEL_ID"]
REVIEW_BELOW = 0.7  # confidence under this goes to the human review queue

PROMPT = """You extract structured data from an Indian government notice (English or Hindi).
Return ONLY a JSON object, no markdown, with these keys:
category: one of SCHOOL, GRAP, SHELTER, OTHER
district: string (use "Delhi" if the whole city/state)
title: short English title
summary_en: 1-2 plain-language sentences for a parent or worker
summary_hi: the same in simple Hindi
effective_from: YYYY-MM-DD or null
effective_to: YYYY-MM-DD or null
applies_to: list of strings (e.g. classes, boards, vehicle or work types)
issued_date: YYYY-MM-DD or null
circular_no: string or null
supersedes_circular_no: string or null (if it cancels or revises an earlier order)
source_page: page number where the key rule appears
confidence: number 0-1 for how sure you are
Use null when a value is not in the text. Never guess dates.

NOTICE TEXT:
"""


def ocr(bucket, key):
    job = textract.start_document_text_detection(
        DocumentLocation={"S3Object": {"Bucket": bucket, "Name": key}}
    )["JobId"]
    while True:
        r = textract.get_document_text_detection(JobId=job)
        if r["JobStatus"] != "IN_PROGRESS":
            break
        time.sleep(3)
    if r["JobStatus"] != "SUCCEEDED":
        raise RuntimeError(f"Textract failed: {r.get('StatusMessage')}")
    pages, token = {}, None
    while True:
        for b in r["Blocks"]:
            if b["BlockType"] == "LINE":
                pages.setdefault(b.get("Page", 1), []).append(b["Text"])
        token = r.get("NextToken")
        if not token:
            break
        r = textract.get_document_text_detection(JobId=job, NextToken=token)
    return "\n".join(f"[page {p}]\n" + "\n".join(l) for p, l in sorted(pages.items()))


def extract_json(text):
    resp = bedrock.converse(
        modelId=MODEL_ID,
        messages=[{"role": "user", "content": [{"text": PROMPT + text[:30000]}]}],
        inferenceConfig={"maxTokens": 1500, "temperature": 0},
    )
    out = resp["output"]["message"]["content"][0]["text"]
    out = re.sub(r"^```(?:json)?|```$", "", out.strip(), flags=re.M).strip()
    return json.loads(out, parse_float=Decimal)


def handler(event, _ctx):
    for rec in event["Records"]:
        bucket = rec["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(rec["s3"]["object"]["key"])
        sha = hashlib.sha256(s3.get_object(Bucket=bucket, Key=key)["Body"].read()).hexdigest()
        if "Item" in docs_t.get_item(Key={"pk": sha}):
            print("duplicate, skipping", key)
            continue

        data = extract_json(ocr(bucket, key))
        conf = float(data.get("confidence") or 0)
        pk = f"{data.get('category', 'OTHER')}#{data.get('district') or 'Delhi'}"
        sk = f"{data.get('issued_date') or '0000-00-00'}#{sha[:8]}"

        # TODO (Vanisha): change detection - if supersedes_circular_no is set, find the older
        # notice in this pk, set its superseded_by = sk, and store a diff of dates/rules.
        notices_t.put_item(Item={
            **data, "pk": pk, "sk": sk, "source_key": key, "doc_hash": sha,
            "status": "needs_review" if conf < REVIEW_BELOW else "published",
        })
        docs_t.put_item(Item={"pk": sha, "source_key": key, "notice_pk": pk, "notice_sk": sk})
    return {"ok": True}
