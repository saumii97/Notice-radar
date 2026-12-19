import json, os, time, boto3

table = boto3.resource("dynamodb").Table(os.environ.get("SUBSCRIBERS_TABLE", "Subscribers"))
HEADERS = {"Access-Control-Allow-Origin": "*", "Content-Type": "application/json"}
VALID_CLASSES = {"Nursery", "LKG", "UKG"} | {str(i) for i in range(1, 13)}

def handler(event, context):
    try:
        b = json.loads(event.get("body") or "{}")
        for k in ("district", "email", "classLevel", "language"):
            if k not in b:
                return {"statusCode": 400, "headers": HEADERS,
                        "body": json.dumps({"error": f"missing {k}"})}

        class_level = str(b["classLevel"])
        if class_level not in VALID_CLASSES:
            return {"statusCode": 400, "headers": HEADERS,
                    "body": json.dumps({"error": "invalid classLevel"})}

        table.put_item(Item={
            "district": b["district"],
            "email": b["email"].strip().lower(),
            "classLevel": class_level,
            "language": b["language"] if b["language"] in ("en", "hi") else "en",
            "createdAt": int(time.time()),
        })
        return {"statusCode": 200, "headers": HEADERS, "body": json.dumps({"ok": True})}
    except Exception as e:
        print(e)
        return {"statusCode": 500, "headers": HEADERS, "body": json.dumps({"error": "server"})}