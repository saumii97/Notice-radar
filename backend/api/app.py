import json, os
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key

table = boto3.resource("dynamodb").Table(os.environ["NOTICES_TABLE"])


def _enc(o):
    return float(o) if isinstance(o, Decimal) else str(o)


def handler(event, _ctx):
    q = event.get("queryStringParameters") or {}
    topic = q.get("topic", "SCHOOL#Delhi")  # e.g. SCHOOL#Delhi, GRAP#Delhi
    items = table.query(KeyConditionExpression=Key("pk").eq(topic), ScanIndexForward=False)["Items"]
    items = [i for i in items if i.get("status") == "published" and not i.get("superseded_by")]
    return {"statusCode": 200, "headers": {"Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"}, "body": json.dumps(items, default=_enc)}
