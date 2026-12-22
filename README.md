\# Study Notes App



Asynchronous note summarization pipeline on AWS (`ap-south-1`).



\## Architecture

\- `API Gateway` -> `IngestFunction` -> `SQS` (DLQ backing) -> `WorkerFunction` -> `DynamoDB` + `SNS`

\- Frontend: standalone `frontend/index.html` with mock mode and live polling (`POST /notes`, `GET /notes/{id}`).



\## Worker Environment Variables

\- `TABLE\_NAME`

\- `QUEUE\_URL`

\- `TOPIC\_ARN`



\## Local Frontend Check

1\. Open `frontend/index.html` in a browser.

2\. Leave \*\*API Base URL\*\* blank to test mock `PENDING` -> `COMPLETED` flow.

3\. Paste the deployed API Gateway base URL (no trailing slash) for live verification.



