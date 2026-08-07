# Testing Strategy

## Levels

- **Unit tests** (`tests/unit/`): pure logic — LLM structured-output
  validation, the Asana/Jira provider factory, Slack HMAC signature
  verification, and idempotency at the service layer.
- **Integration tests** (`tests/integration/`): full FastAPI app via
  `httpx.AsyncClient` against an in-memory SQLite database, with every
  external HTTP call (LLM, Notion, Slack, task provider) mocked with
  `unittest.mock.AsyncMock`/`patch`.

## Running

```bash
pytest -v                 # everything
pytest tests/unit -v
pytest tests/integration -v
pytest -k slack_signature -v
```

## What's covered

- Valid/invalid structured LLM output (Pydantic validation)
- Duplicate meeting rejection (idempotency)
- Successful end-to-end ingest → pending_approval → GET detail
- Slack signature: valid, tampered body, stale timestamp, wrong secret
- Slack Approve flow creating tasks via a mocked task client
- API-key enforcement on the ingest endpoint

## What's intentionally out of scope for automated tests

- Live calls to Anthropic/OpenAI, Notion, Asana, Jira, or Slack — the test
  suite never makes real network calls, by design, so it's fast and doesn't
  depend on external service availability or consume API credits.
- Load/performance testing (see README → Performance).

## CI

`.github/workflows/ci.yml` runs `ruff check` and the full `pytest` suite
against a real Postgres service container on every push/PR to `main`, using
disposable test credentials (never real secrets).
