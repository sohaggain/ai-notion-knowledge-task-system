# Troubleshooting

## `503 Service Unavailable` from `/api/v1/meetings/ingest`

`API_KEY` is not set in the server's environment. Set it in `.env` (or your
deployment's secret store) and restart the service.

## `401 Unauthorized` from ingest

The `X-API-Key` header is missing or doesn't match `API_KEY` exactly.
Values are compared with `hmac.compare_digest`, so even a trailing space
will cause a mismatch.

## `409 Conflict` from ingest

The `external_meeting_id` has already been processed. This is expected
behavior for idempotency — check `GET /api/v1/meetings/{id}` (you'll need
the internal `id`, not the external one, unless you add a lookup-by-external-id
endpoint) or query the database directly for the meeting's current status.

## `502 Bad Gateway` from ingest

The LLM provider call failed or returned output that didn't match the
expected schema. Check:
- `ANTHROPIC_API_KEY`/`OPENAI_API_KEY` is valid and has quota
- The configured model name is correct and available to your account
- Application logs for the specific `LLMProviderError` message

## Notion page not created but the meeting still succeeded

By design, a Notion failure does not abort the pipeline. Check `audit_log`
for a `notion_page_failed` event and its `payload.error`, and confirm
`NOTION_API_KEY` has been shared with the target database in Notion (a
Notion integration must be explicitly connected to a database from the
Notion UI, in addition to the API key being valid).

## Slack button click returns `401`

- Confirm `SLACK_SIGNING_SECRET` matches the value shown in your Slack
  app's "Basic Information" page.
- Confirm the server's clock is reasonably in sync (NTP) — requests older
  than 5 minutes are rejected as a replay-attack mitigation.

## Tasks not created after clicking Approve

- Confirm `TASK_PROVIDER` and the matching Asana/Jira credentials are set.
- Check each action item's `status` via `GET /api/v1/meetings/{id}` —
  `failed` items include the underlying error in `audit_log`
  (`task_creation_failed`).

## Tests fail locally with a database connection error

The test suite uses an in-memory SQLite database and should not require a
running PostgreSQL instance. If you see a connection error, check that
`conftest.py`'s environment defaults haven't been overridden by a stray
`.env` file being loaded during test collection.
