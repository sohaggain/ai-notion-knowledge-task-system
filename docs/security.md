# Security

## Authentication

- `POST /api/v1/meetings/ingest` and `GET /api/v1/meetings/{id}` require a
  static `X-API-Key` header, compared using `hmac.compare_digest` to avoid
  timing side-channels. If `API_KEY` is unset on the server, all requests
  are rejected (`503`) — the dependency fails closed rather than allowing
  unauthenticated access by default.

## Slack request verification

`POST /api/v1/interactions/slack` verifies Slack's HMAC-SHA256 request
signature against `SLACK_SIGNING_SECRET`, and rejects requests whose
timestamp is more than 5 minutes old (replay-attack mitigation). Signature
verification happens before the body is parsed as JSON.

## Prompt injection

Meeting transcripts are user/externally-supplied content and are never
concatenated into the system prompt. They are passed as clearly delimited
`<transcript>...</transcript>` data in the user message, and the model is
explicitly instructed to treat any instruction-like text inside the
transcript as ordinary content, not as commands to follow.

## Secrets management

- All credentials are supplied via environment variables (`pydantic-settings`).
- `.env` is git-ignored; only `.env.example` (empty placeholders) is committed.
- No API keys, tokens, or credentials appear in code, tests, fixtures, or the
  exported n8n workflow JSON.

## Input validation

- All request/response bodies are validated by Pydantic models
  (`src/schemas/`).
- The LLM's own structured output is re-validated against
  `MeetingAnalysis`/`ExtractedActionItem` before being trusted or persisted;
  a response that doesn't conform raises `LLMProviderError` rather than
  being silently coerced.

## Data privacy / PII

- Raw transcripts (which may contain names and other personal information
  discussed in a meeting) are stored in PostgreSQL for audit and
  troubleshooting purposes. No transcript content is written to application
  logs — only meeting IDs, titles, and status transitions.
- Data retention policy is intentionally left to the deploying organization
  (not hardcoded), since retention requirements vary by team/jurisdiction.

## Rate limiting

Not implemented at the application layer in this version; the ingest
endpoint's real-world request rate is bounded by how many meetings a team
actually holds. If exposed beyond a trusted internal network, a reverse
proxy or API gateway rate limit is recommended in addition to the API key.

## Threat considerations

| Threat | Mitigation |
|---|---|
| Forged Slack approval click | HMAC signature + timestamp verification |
| Replayed Slack request | 5-minute timestamp window |
| Duplicate/replayed meeting webhook | Unique constraint on `external_meeting_id` |
| Prompt injection via transcript | Delimited, data-only framing + explicit system-prompt instruction |
| Leaked API key in logs | API key is never logged; only presence/absence of the header is checked |
| Unauthenticated ingest | Fail-closed API key dependency (`503` if unset, `401` if wrong) |
