import json
import os
import uuid
from datetime import datetime, timezone
from urllib.parse import urlparse
import boto3

dynamodb = boto3.resource("dynamodb")
sqs = boto3.client("sqs")

table = dynamodb.Table(os.environ["TABLE_NAME"])
queue_url = os.environ["QUEUE_URL"]


def handler(event, context):
    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return {"statusCode": 400, "body": json.dumps({"error": "Invalid JSON"})}

    url = (body.get("url") or "").strip()
    email = (body.get("email") or "").strip()

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return {"statusCode": 400, "body": json.dumps({"error": "Valid URL required"})}

    job_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    table.put_item(
        Item={
            "PK": f"JOB#{job_id}",
            "jobId": job_id,
            "url": url,
            "email": email,
            "status": "PENDING",
            "createdAt": now,
        }
    )

    sqs.send_message(
        QueueUrl=queue_url,
        MessageBody=json.dumps({"jobId": job_id, "url": url, "email": email}),
    )

    return {
        "statusCode": 202,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"jobId": job_id, "status": "PENDING"}),
    }
