import json, os
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key

table = boto3.resource("dynamodb").Table(os.environ["NOTICES_TABLE"])


def _enc(o):
    return float(o) if isinstance(o, Decimal) else str(o)


def handler(event, _ctx):
    q = event.get("queryStringParameters") or {}
    topic = q.get("topic", "SCHOOL#Delhi")  # e.g. SCHOOL#Delhi
    history = q.get("history") in ("1", "true", "yes")  # include notices that were replaced
    items, kwargs = [], {"KeyConditionExpression": Key("pk").eq(topic), "ScanIndexForward": False}
    while True:  # newest first; follow pages in case the table grows
        page = table.query(**kwargs)
        items += page["Items"]
        if "LastEvaluatedKey" not in page:
            break
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    items = [i for i in items if i.get("status") == "published" and (history or not i.get("superseded_by"))]
    return {"statusCode": 200, "headers": {"Content-Type": "application/json"},
            "body": json.dumps(items, default=_enc, ensure_ascii=False)}
