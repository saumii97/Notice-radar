"""POST /subscribe -> stores a parent's alert preferences in DynamoDB."""
import base64, json, os, re, time

import boto3

table = boto3.resource("dynamodb").Table(os.environ["SUBSCRIBERS_TABLE"])
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,200}\.[^@\s]{2,20}$")
LANGS = {"en": "en", "english": "en", "hi": "hi", "hindi": "hi", "हिंदी": "hi"}


def _resp(code, body):
    return {"statusCode": code, "headers": {"Content-Type": "application/json"},
            "body": json.dumps(body, ensure_ascii=False)}


def handler(event, _ctx):
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8")
    try:
        data = json.loads(raw)
    except ValueError:
        return _resp(400, {"ok": False, "error": "Body must be JSON"})

    email = str(data.get("email", "")).strip().lower()
    district = str(data.get("district", "Delhi")).strip()[:40]
    child_class = str(data.get("child_class", data.get("class", ""))).strip()[:20]
    lang = LANGS.get(str(data.get("language", "en")).strip().lower())

    if not EMAIL.match(email):
        return _resp(400, {"ok": False, "error": "Enter a valid email"})
    if not lang:
        return _resp(400, {"ok": False, "error": "Language must be en or hi"})
    if not district or not child_class:
        return _resp(400, {"ok": False, "error": "district and child_class are required"})

    # one row per email: subscribing again updates the preferences
    table.put_item(Item={"email": email, "district": district, "child_class": child_class,
                         "language": lang, "created_at": int(time.time())})
    return _resp(200, {"ok": True})
