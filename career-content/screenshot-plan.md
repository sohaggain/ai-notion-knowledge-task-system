# Screenshot Plan

Capture these once the service is running against real (or sandbox) Notion,
Slack, and Asana/Jira accounts. Save under `docs/screenshots/` using these
filenames:

1. `01-swagger-api-docs.png` — FastAPI `/docs` page showing all endpoints
2. `02-meeting-ingest-request.png` — a successful `POST /api/v1/meetings/ingest` call (Swagger UI or Postman) with its `202` response
3. `03-notion-knowledge-page.png` — the resulting Notion page with summary, decisions, and action items
4. `04-slack-approval-message.png` — the Slack message with summary + Approve/Reject buttons
5. `05-slack-confirmation.png` — the Slack confirmation after clicking Approve
6. `06-asana-task-created.png` (or `06-jira-task-created.png`) — the created task in Asana or Jira
7. `07-database-audit-log.png` — a `SELECT * FROM audit_log` for one meeting, showing the full event trail
8. `08-ci-pipeline-passing.png` — the GitHub Actions run showing lint + tests green

Do not fabricate or mock up these screenshots — capture from a real running
instance before publishing the repository.
