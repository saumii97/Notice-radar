"""DynamoDB stream on NoticesTable -> email matching subscribers via SES."""
import os, re
from datetime import date

import boto3
from boto3.dynamodb.types import TypeDeserializer

ORDER = ["Nursery", "LKG", "UKG", "I", "II", "III", "IV", "V", "VI",
         "VII", "VIII", "IX", "X", "XI", "XII"]
LOOKUP = {x.lower(): x for x in ORDER}

ses = boto3.client("ses")
table = boto3.resource("dynamodb").Table(os.environ["SUBSCRIBERS_TABLE"])
SENDER = os.environ.get("SES_SENDER", "")
deser = TypeDeserializer()


def class_label(value):
    """'Class 5' / '5' -> 'V'; 'Nursery' -> 'Nursery'."""
    s = re.sub(r"^class\s*", "", str(value).strip(), flags=re.I)
    if s.isdigit():
        n = int(s)
        return ORDER[2 + n] if 1 <= n <= 12 else None
    return LOOKUP.get(s.lower())


def in_ranges(ranges, label):
    if not ranges:
        return True
    if label is None:
        return False
    i = ORDER.index(label)
    return any(ORDER.index(r["from"]) <= i <= ORDER.index(r["to"])
               for r in ranges if r.get("from") in ORDER and r.get("to") in ORDER)


def all_subscribers():
    kwargs = {}
    while True:
        page = table.scan(**kwargs)
        yield from page["Items"]
        if "LastEvaluatedKey" not in page:
            return
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def build_email(notice, lang):
    if lang == "hi":
        title = (notice.get("title_hi") or notice.get("rule_hi")
                 or notice.get("title") or notice.get("rule") or "नया नोटिस")
        summary = notice.get("summary_hi") or notice.get("summary_en") or ""
        labels = ("प्रभावी", "अगले आदेश तक", "स्रोत", "पृष्ठ")
    else:
        title = notice.get("title") or notice.get("rule") or "New notice"
        summary = notice.get("summary_en") or notice.get("summary_hi") or ""
        labels = ("Effective", "until further notice", "Source", "page")

    frm = notice.get("effective_from") or "-"
    to = notice.get("effective_to") or labels[1]
    source = notice.get("file_name") or "-"
    if notice.get("source_page"):
        source += f", {labels[3]} {notice['source_page']}"

    parts = [title]
    if summary and summary != title:
        parts.append(summary)
    body = "\n\n".join(parts) + f"\n\n{labels[0]}: {frm} -> {to}\n{labels[2]}: {source}\n"
    return f"Notice Radar: {title[:80]}", body


def handler(event, _ctx):
    if not SENDER:
        print("SES_SENDER is not set; no emails sent")
        return

    today = date.today().isoformat()
    for rec in event.get("Records", []):
        if rec.get("eventName") != "INSERT":      # ignore updates (e.g. superseded_by)
            continue
        notice = {k: deser.deserialize(v) for k, v in rec["dynamodb"]["NewImage"].items()}

        if notice.get("status") not in (None, "published") or notice.get("superseded_by"):
            continue
        if notice.get("effective_to") and notice["effective_to"] < today:
            continue

        district = str(notice.get("district") or notice.get("pk", "").split("#")[-1]).lower()
        ranges = notice.get("class_ranges")

        for sub in all_subscribers():
            if str(sub.get("district", "")).lower() != district:
                continue
            if not in_ranges(ranges, class_label(sub.get("child_class", ""))):
                continue

            subject, body = build_email(notice, sub.get("language", "en"))
            try:
                ses.send_email(
                    Source=SENDER,
                    Destination={"ToAddresses": [sub["email"]]},
                    Message={"Subject": {"Data": subject, "Charset": "UTF-8"},
                             "Body": {"Text": {"Data": body, "Charset": "UTF-8"}}},
                )
                print("sent", sub["email"])
            except Exception as e:                 # e.g. unverified recipient in SES sandbox
                print("failed", sub["email"], e)