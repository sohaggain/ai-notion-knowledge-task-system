# n8n Workflow — Node-by-Node

File: `workflows/ai-notion-knowledge-task-system.n8n.json`

## Trigger

**Webhook - Meeting Ended** (`n8n-nodes-base.webhook`)
Path: `/webhook/meeting-ended`. Expects a JSON body with at least
`meeting_id`, `title`, `attendees`, and `transcript`. The exact upstream
source (Zoom, Google Meet + a transcription tool, or a manual form) is left
to the deploying team's existing meeting stack.

## Validation

**IF - Has Transcript** (`n8n-nodes-base.if`)
Guards against empty/malformed payloads before calling the API. Empty
transcripts are routed to a Slack alert instead of the ingest call.

## AI + Integration Processing (delegated)

**HTTP Request - Ingest Meeting** (`n8n-nodes-base.httpRequest`)
`POST {MEETING_API_BASE_URL}/api/v1/meetings/ingest` with `X-API-Key` from
an n8n credential/environment variable. This single call triggers the
entire AI-summary → Notion → approval-gate → Slack-notification sequence
server-side — n8n does not call Notion, Asana/Jira, or Slack directly, so
that logic is defined once (in the tested FastAPI service) rather than
duplicated between the workflow and the API.

## Error Handling

**IF - Ingest Failed** checks for a non-`202` response and routes to
**Slack - Alert On Failure**, posting to `#automation-alerts` so a human is
notified immediately rather than the meeting silently disappearing.

## Approval loop (outside n8n)

The Slack Approve/Reject buttons posted by the API call Slack's
Interactivity Request URL directly, which points at
`/api/v1/interactions/slack` on the FastAPI service — not through n8n. This
keeps the signed approval token (which authorizes a real side effect:
creating tasks) inside a single trust boundary rather than passing through
an additional system.

## Credentials

The exported JSON contains no tokens — only references to
`$env["MEETING_API_BASE_URL"]` / `$env["MEETING_API_KEY"]` and an n8n Slack
credential, both of which are configured inside the n8n instance, not in
the export file.
