import json
import os
import boto3

try:
    from .extract import fetch_source_text
    from .summarize import generate_study_notes
except ImportError:
    from extract import fetch_source_text
    from summarize import generate_study_notes

dynamodb = boto3.resource("dynamodb")
sns = boto3.client("sns")


def _update_job(table, job_id: str, values: dict) -> None:
    expr_parts = []
    names = {}
    attrs = {}
    for idx, (key, val) in enumerate(values.items()):
        nk = f"#k{idx}"
        vk = f":v{idx}"
        names[nk] = key
        attrs[vk] = val
        expr_parts.append(f"{nk} = {vk}")
    table.update_item(
        Key={"jobId": job_id},
        UpdateExpression="SET " + ", ".join(expr_parts),
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=attrs,
    )


def _publish_status(topic_arn: str, subject: str, payload: dict) -> None:
    if not topic_arn:
        return
    sns.publish(
        TopicArn=topic_arn,
        Subject=subject[:100],
        Message=json.dumps(payload),
    )


def lambda_handler(event, context):
    table_name = os.environ.get("TABLE_NAME", "StudyNotesTable")
    topic_arn = os.environ.get("TOPIC_ARN", "")
    table = dynamodb.Table(table_name)

    for record in event.get("Records", []):
        body = json.loads(record.get("body", "{}"))
        job_id = body.get("jobId")
        url = body.get("url", "")
        if not job_id:
            continue

        _update_job(table, job_id, {"status": "PROCESSING"})

        try:
            source_type, fallback_title, text = fetch_source_text(url)
            notes = generate_study_notes(source_type, fallback_title, text)
            result = {
                "status": "COMPLETED",
                "title": notes["title"],
                "takeaways": notes["takeaways"],
                "flashcards": notes["flashcards"],
                "error": None,
            }
            _update_job(table, job_id, result)
            _publish_status(
                topic_arn,
                f"Study notes ready: {job_id}",
                {"jobId": job_id, "status": "COMPLETED", "title": notes["title"]},
            )
        except Exception as exc:
            err = str(exc)[:500]
            _update_job(table, job_id, {"status": "FAILED", "error": err})
            _publish_status(
                topic_arn,
                f"Study notes failed: {job_id}",
                {"jobId": job_id, "status": "FAILED", "error": err},
            )

    return {"ok": True}
