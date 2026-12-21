import json
import os
import boto3

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])


def handler(event, context):
    job_id = (event.get("pathParameters") or {}).get("id", "").strip()
    if not job_id:
        return {"statusCode": 400, "body": json.dumps({"error": "Missing id"})}

    resp = table.get_item(Key={"PK": f"JOB#{job_id}"})
    item = resp.get("Item")

    if not item:
        return {"statusCode": 404, "body": json.dumps({"error": "Job not found"})}

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(item),
    }
