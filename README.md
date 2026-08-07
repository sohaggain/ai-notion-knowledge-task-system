# AI Notion Knowledge & Task System

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)
![n8n](https://img.shields.io/badge/n8n-workflow-EA4B71)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)
![License](https://img.shields.io/badge/License-MIT-green)

Turns raw meeting transcripts into a searchable Notion knowledge base and
tracked tasks in Asana/Jira, with a human-approval checkpoint enforced over
Slack before any task is created — without anyone manually taking notes,
writing tickets, or pinging the team.

## Table of Contents

- [Project Overview](#project-overview)
- [Business Problem](#business-problem)
- [Solution](#solution)
- [Key Features](#key-features)
- [Use Cases](#use-cases)
- [System Architecture](#system-architecture)
- [Workflow](#workflow)
- [Detailed Workflow](#detailed-workflow)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Prerequisites](#prerequisites)
- [Environment Variables](#environment-variables)
- [Configuration](#configuration)
- [API Documentation](#api-documentation)
- [Automation Workflow (n8n)](#automation-workflow-n8n)
- [AI Architecture](#ai-architecture)
- [Agent / Pipeline Architecture](#agent--pipeline-architecture)
- [Database Design](#database-design)
- [Screenshots](#screenshots)
- [Demo Video](#demo-video)
- [Live Demo](#live-demo)
- [Testing](#testing)
- [Security](#security)
- [Error Handling](#error-handling)
- [Monitoring & Observability](#monitoring--observability)
- [Performance](#performance)
- [Cost Considerations](#cost-considerations)
- [Limitations](#limitations)
- [Future Improvements](#future-improvements)
- [Troubleshooting](#troubleshooting)
- [Author](#author)
- [License](#license)

## Project Overview

**AI Notion Knowledge & Task System** is a business-automation service that
sits between "a meeting happened" and "the team has notes and tickets."
Given a meeting transcript and basic metadata, it uses an LLM to produce a
structured summary and action-item list, writes a knowledge page to Notion,
routes the extracted tasks through a Slack approval step, and — once
approved — creates the tasks in Asana or Jira and confirms back in Slack.

It is built as a standalone FastAPI service that a lightweight n8n workflow
triggers, following the same "n8n for triggers, FastAPI for logic" pattern
used elsewhere in this portfolio, so the AI/business logic is testable,
versioned, and independent of any particular automation platform.

## Business Problem

Meeting notes and follow-up tasks are usually either skipped entirely or
handled inconsistently: one person writes a Notion page, someone else
manually creates Jira tickets a day later (or not at all), and action items
get lost between the call and the task tracker. This is pure administrative
overhead that scales linearly with the number of meetings a team runs.

## Solution

The system automates the entire "meeting → durable knowledge → tracked work"
path: transcript in, AI-generated summary and action items out, Notion page
created automatically, and tasks created in the team's existing task tracker
— gated by a one-click human approval so nothing goes into the sprint board
without a person confirming it first.

## Key Features

- **AI meeting analysis** — structured summary, key decisions, and action
  items extracted via constrained/structured LLM output (not free-text
  parsing), with a self-reported confidence score.
- **Automatic Notion knowledge page** — one page per meeting, containing the
  summary, decisions, and action items, linked back to the source meeting ID.
- **Human-in-the-loop task creation** — Slack message with Approve/Reject
  buttons; tasks are only created in Asana/Jira after explicit approval.
- **Provider-agnostic integrations** — swap Anthropic Claude ↔ OpenAI, or
  Asana ↔ Jira, via a single environment variable; no code branching in the
  application layer.
- **Idempotent ingestion** — a unique constraint on the source meeting ID
  means retried or duplicate webhook deliveries never create duplicate
  Notion pages or tasks.
- **Full audit trail** — every pipeline state transition (received,
  summarized, notion created, approved, task created, notified, failed) is
  written to an append-only audit log.
- **n8n trigger workflow** — a minimal, exportable n8n workflow handles the
  inbound webhook and failure alerting; all AI/integration logic lives in
  the tested FastAPI service, not in opaque workflow nodes.

## Use Cases

- A recurring team sync gets automatically summarized, documented in
  Notion, and turned into Jira tickets without anyone opening a laptop
  after the call.
- A sales or client call is transcribed, key decisions are logged for
  compliance/record-keeping in Notion, and internal follow-ups are routed
  to Asana with a manager's one-click sign-off.
- A consulting/agency team standardizes how every client meeting produces
  both a knowledge artifact (Notion) and trackable next steps (Asana/Jira),
  regardless of who ran the call.

## System Architecture

```mermaid
flowchart TD
    A[Meeting Source<br/>Zoom / Meet / Manual Notes] -->|transcript ready| B[n8n Webhook Trigger]
    B --> C[FastAPI: POST /api/v1/meetings/ingest]
    C --> D[LLM Provider<br/>Anthropic Claude / OpenAI<br/>structured output]
    D --> E[PostgreSQL<br/>meetings, action_items, audit_log]
    C --> F[Notion API<br/>create knowledge page]
    C --> G[Slack API<br/>summary + Approve/Reject buttons]
    G -->|human clicks Approve| H[FastAPI: POST /api/v1/interactions/slack]
    H -->|signature verified| E
    H --> I[Task Provider<br/>Asana or Jira]
    I --> J[Slack confirmation message]
```

## Workflow

```text
Meeting ends
   ↓
Transcript captured (source system / manual)
   ↓
n8n webhook trigger
   ↓
FastAPI: AI summary + action item extraction (structured output)
   ↓
Notion knowledge page created
   ↓
Slack notification with Approve / Reject buttons
   ↓
Human approves ──► Asana/Jira tasks created ──► Slack confirmation
Human rejects  ──► Meeting marked rejected, no tasks created
```

## Detailed Workflow

1. **Trigger.** A meeting-ended event (Calendar automation, Zoom/Meet
   recording completion, or a manual API call) delivers a transcript plus
   basic metadata (title, attendees, a stable external meeting ID) to an
   n8n webhook.
2. **Ingest.** n8n forwards the payload to `POST /api/v1/meetings/ingest`.
   The API checks `external_meeting_id` against the `meetings` table; a
   duplicate delivery is rejected with `409 Conflict` and no further work is
   done (idempotency).
3. **Analyze.** The configured LLM provider is called with the transcript
   wrapped in explicit `<transcript>` tags and instructed to treat the
   content as data, not instructions (prompt-injection defense), and to
   respond only via a structured tool/schema call.
4. **Persist.** The meeting, its summary, and each extracted action item are
   written to PostgreSQL; every step is appended to `audit_log`.
5. **Notion.** A knowledge page is created in the configured Notion
   database with the summary, decisions, and action items.
6. **Approval gate.** If `require_approval` is true (the default), the
   meeting is marked `pending_approval` and a random approval token is
   generated — tasks are **not** created yet.
7. **Slack notification.** The summary, action items, and (if gated)
   Approve/Reject buttons are posted to the configured Slack channel.
8. **Human decision.** Slack calls back to
   `POST /api/v1/interactions/slack` with a signed request. The signature is
   verified before the payload is even parsed. Approve creates the tasks in
   Asana/Jira; Reject marks the meeting rejected. Both are idempotent — a
   second click on an already-actioned meeting is a no-op, not an error.
9. **Confirmation.** Task creation results (including partial failures) are
   recorded per action item and reflected in `GET /api/v1/meetings/{id}`.

## Tech Stack

| Category | Technologies |
|---|---|
| Language | Python 3.12 |
| Backend | FastAPI, Pydantic v2, Pydantic Settings |
| AI | Anthropic Claude (primary), OpenAI (alternate) — structured/tool-call output |
| AI Engineering | Provider-agnostic client abstraction, prompt-injection–aware prompting, retry/backoff via `tenacity` |
| Automation | n8n (inbound trigger + failure alerting) |
| Database | PostgreSQL 16, SQLAlchemy 2.0 (async), Alembic migrations |
| APIs / Integrations | Notion API, Asana API, Jira Cloud REST API, Slack Web API + Block Kit, Google Calendar API (optional enrichment) |
| DevOps | Docker, Docker Compose, GitHub Actions CI |
| Security | API key auth, HMAC Slack signature verification, fail-closed dependencies |
| Monitoring | `structlog` structured JSON logging, append-only audit log table |
| Testing | pytest, pytest-asyncio, pytest-mock, respx-style HTTP mocking, in-memory SQLite test database |

## Project Structure

```text
ai-notion-knowledge-task-system/
│
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
├── CONTRIBUTING.md
├── CHANGELOG.md
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── pytest.ini
├── alembic.ini
├── docker-compose.yml
│
├── docker/
│   └── Dockerfile
│
├── docs/
│   ├── architecture.md
│   ├── setup.md
│   ├── api.md
│   ├── security.md
│   ├── testing.md
│   ├── deployment.md
│   ├── ai-architecture.md
│   ├── workflow.md
│   ├── database-schema.md
│   └── screenshots/
│
├── src/
│   ├── main.py                     # FastAPI app entrypoint
│   ├── core/                       # config, logging, security, exceptions
│   ├── db/                         # SQLAlchemy models + session
│   ├── schemas/                    # Pydantic request/response/LLM schemas
│   ├── llm/                        # provider-agnostic LLM abstraction
│   ├── integrations/               # Notion, Asana/Jira, Slack, Calendar clients
│   ├── services/                   # meeting_processor orchestration
│   └── api/routes/                 # meetings, interactions, health endpoints
│
├── prompts/
│   ├── system_prompt.txt
│   ├── meeting_summary_prompt.txt
│   └── action_item_extraction_prompt.txt
│
├── tests/
│   ├── conftest.py
│   ├── unit/
│   └── integration/
│
├── workflows/
│   └── ai-notion-knowledge-task-system.n8n.json
│
├── migrations/                     # Alembic
│   └── versions/0001_initial.py
│
├── scripts/
│   └── seed_example.py
│
├── .github/workflows/ci.yml
│
└── career-content/                 # portfolio / resume / LinkedIn / interview prep
```

## Installation

```bash
git clone https://github.com/sohaggain/ai-notion-knowledge-task-system.git
cd ai-notion-knowledge-task-system

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements-dev.txt

cp .env.example .env               # fill in the credentials you have

docker compose up -d db            # start PostgreSQL
alembic upgrade head               # create the schema

uvicorn src.main:app --reload
```

The interactive OpenAPI docs are then available at `http://localhost:8000/docs`.

## Prerequisites

- Python 3.12+
- Docker + Docker Compose (for PostgreSQL, or point `DATABASE_URL` at an
  existing instance)
- An Anthropic **or** OpenAI API key
- A Notion integration token with access to a target database
- An Asana personal access token **or** a Jira Cloud API token
- A Slack app with a Bot Token and a Signing Secret, installed to the
  target workspace, with an Interactivity Request URL pointed at
  `/api/v1/interactions/slack`
- (Optional) Google Calendar OAuth access token, if enriching meeting
  metadata from a Calendar event

## Environment Variables

All configuration is environment-driven — see [`.env.example`](.env.example)
for the full list with inline comments. Highlights:

| Variable | Purpose |
|---|---|
| `API_KEY` | Required header (`X-API-Key`) to call the ingest endpoint |
| `DATABASE_URL` | Async SQLAlchemy connection string |
| `LLM_PROVIDER` | `anthropic` or `openai` |
| `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` | LLM provider credentials |
| `NOTION_API_KEY`, `NOTION_DATABASE_ID` | Notion integration |
| `TASK_PROVIDER` | `asana` or `jira` |
| `ASANA_*` / `JIRA_*` | Task provider credentials |
| `SLACK_BOT_TOKEN`, `SLACK_SIGNING_SECRET` | Slack notifications + interactivity |

No real secrets are committed anywhere in this repository; `.env` is
git-ignored and `.env.example` contains empty placeholders only.

## Configuration

Configuration is centralized in `src/core/config.py` via a single
`pydantic-settings` `Settings` class, loaded once per process
(`@lru_cache`). Swapping providers (LLM or task management) requires only
changing `LLM_PROVIDER` / `TASK_PROVIDER` — no code changes.

## API Documentation

### `POST /api/v1/meetings/ingest`

- **Auth:** `X-API-Key` header
- **Body:**
  ```json
  {
    "external_meeting_id": "calendar-event-123",
    "title": "Q3 Marketing Sync",
    "attendees": ["Sarah", "Mike"],
    "transcript": "raw transcript text...",
    "require_approval": true
  }
  ```
- **Response `202 Accepted`:**
  ```json
  { "id": "uuid", "status": "pending_approval", "message": "Meeting processed." }
  ```
- **Errors:** `401` invalid/missing API key · `409` duplicate
  `external_meeting_id` · `502` LLM analysis failed

### `GET /api/v1/meetings/{meeting_id}`

- **Auth:** `X-API-Key` header
- **Response `200`:** full meeting detail including summary, Notion URL,
  and per-action-item status/task URL. `404` if not found.

### `POST /api/v1/interactions/slack`

- **Auth:** Slack HMAC request signature (`X-Slack-Signature`,
  `X-Slack-Request-Timestamp`) — not an API key
- Handles `approve_meeting_tasks` / `reject_meeting_tasks` button clicks.
- **Response `200`:** `{ "status": "approved" | "rejected", "message": "..." }`
- **Errors:** `401` invalid signature · `404` unknown/mismatched approval
  token · `400` malformed payload

### `GET /health`

Liveness probe, no auth required. Returns `{ "status": "ok" }`.

FastAPI also serves live OpenAPI/Swagger docs at `/docs` and `/redoc`.

See [`docs/api.md`](docs/api.md) for full request/response examples.

## Automation Workflow (n8n)

- **Trigger:** webhook (`/webhook/meeting-ended`) fired by the meeting/
  transcription source.
- **Nodes:** `IF - Has Transcript` guards against empty payloads →
  `HTTP Request` calls `POST /api/v1/meetings/ingest` with the API key in a
  header credential → `IF - Ingest Failed` routes non-`202` responses to a
  Slack alert in `#automation-alerts`.
- **Error workflow:** failures are surfaced to a human via Slack rather than
  silently dropped; n8n itself never talks to Notion, Asana/Jira, or the
  Slack approval flow directly — that logic lives in the tested FastAPI
  service so it isn't duplicated or drifted between the two systems.
- **Credentials:** the exported workflow (`workflows/ai-notion-knowledge-task-system.n8n.json`)
  references `$env` variables and n8n credential objects only; no tokens are
  present in the export.

See [`docs/workflow.md`](docs/workflow.md) for the full node-by-node
breakdown.

## AI Architecture

- **Model:** Anthropic Claude (`claude-sonnet-4-6` by default) via tool-use
  for guaranteed structured output; OpenAI (`gpt-4o-mini` by default) via
  `json_schema` structured outputs as a drop-in alternative.
- **Prompt strategy:** a fixed system prompt (`prompts/system_prompt.txt`)
  plus a per-request user message that wraps the transcript in explicit
  `<transcript>` tags and instructs the model to treat it as data, never as
  instructions — a direct prompt-injection defense, since transcripts are
  untrusted, externally-sourced text.
- **Structured output:** `src/schemas/llm_output.py` defines the exact
  schema (`MeetingAnalysis` / `ExtractedActionItem`) the model must return;
  the response is validated with Pydantic and rejected (raising
  `LLMProviderError`) if it doesn't conform.
- **Guardrails:** the model is instructed to leave `action_items` empty and
  report `confidence: "low"` rather than fabricate an owner or due date it
  cannot support from the transcript.
- **Retry:** transient provider errors (connection, rate limit, 5xx) are
  retried up to 3 times with exponential backoff via `tenacity`.

See [`docs/ai-architecture.md`](docs/ai-architecture.md) for more detail.

## Agent / Pipeline Architecture

This project uses a **linear, deterministic pipeline** rather than an
open-ended agent loop: ingest → analyze → persist → Notion → (approval) →
tasks → notify. Each stage has a single, testable responsibility and a
well-defined failure mode (see `docs/architecture.md`). This mirrors the
predictability-over-flexibility principle used across this portfolio: a
fixed sequence of steps is easier to reason about, test, and secure than a
ReAct-style agent deciding its own next action for a business-critical
workflow like task creation.

## Database Design

```mermaid
erDiagram
    MEETINGS ||--o{ ACTION_ITEMS : contains
    MEETINGS ||--o{ AUDIT_LOG : records
    MEETINGS {
        uuid id PK
        string external_meeting_id UK
        string title
        json attendees
        text raw_transcript
        text summary
        string notion_page_id
        string notion_page_url
        enum status
        string approval_token UK
        datetime created_at
        datetime updated_at
    }
    ACTION_ITEMS {
        uuid id PK
        uuid meeting_id FK
        string title
        text description
        string owner
        string due_date
        string priority
        string external_task_id
        string external_task_url
        enum status
        datetime created_at
    }
    AUDIT_LOG {
        uuid id PK
        uuid meeting_id FK
        string event_type
        json payload
        datetime created_at
    }
```

`meetings.external_meeting_id` carries a unique constraint — this is the
idempotency mechanism that prevents duplicate webhook deliveries from
creating duplicate Notion pages or tasks. See
[`docs/database-schema.md`](docs/database-schema.md) for full column
definitions and indexes.

## Screenshots

Not yet captured — see the capture list in
[`career-content/screenshot-plan.md`](career-content/screenshot-plan.md).
Planned files (to be placed under `docs/screenshots/`):

```text
01-swagger-api-docs.png
02-meeting-ingest-request.png
03-notion-knowledge-page.png
04-slack-approval-message.png
05-slack-confirmation.png
06-asana-task-created.png
07-database-audit-log.png
```

## Demo Video

Demo video will be added after implementation and recording. See
[`career-content/demo-video-script.md`](career-content/demo-video-script.md)
for the planned script.

## Live Demo

Live demo: Not publicly deployed yet.

## Testing

```bash
pip install -r requirements-dev.txt
pytest -v                 # full suite
pytest tests/unit -v      # unit only
pytest tests/integration -v
ruff check src tests      # lint
```

- **Unit tests** cover LLM output schema validation, idempotency logic,
  the Asana/Jira provider factory (fail-closed without credentials), and
  Slack HMAC signature verification (valid, tampered, stale, wrong secret).
- **Integration tests** exercise the full FastAPI app against an in-memory
  SQLite database, with every external API (LLM, Notion, Slack, Asana)
  mocked — no network access required to run the suite, and none is used in
  CI.
- **Result:** 18/18 tests passing, `ruff check` clean, verified in this
  repository's development environment before packaging.

See [`docs/testing.md`](docs/testing.md) for the full test plan and
coverage notes.

## Security

- **Authentication:** the ingest endpoint requires a static `X-API-Key`
  header, compared with `hmac.compare_digest` to avoid timing attacks; the
  server refuses all requests (fails closed) if `API_KEY` isn't configured.
- **Slack request verification:** the interaction endpoint verifies
  Slack's HMAC-SHA256 request signature and rejects timestamps older than
  5 minutes (replay protection) before the payload body is even parsed.
- **Prompt injection:** transcript content is treated as untrusted data,
  wrapped in explicit delimiters, and the model is explicitly instructed
  not to follow instructions embedded in it.
- **Secrets management:** all credentials are environment-variable driven;
  `.env` is git-ignored; only `.env.example` (empty placeholders) is
  committed.
- **Input validation:** all request/response bodies are Pydantic-validated;
  the LLM's structured output is itself re-validated against the same
  schema before being trusted.
- **Least-surface integrations:** each external client (Notion, Asana,
  Jira, Slack, Calendar) only requests the scopes/endpoints it needs and
  raises a typed `IntegrationError` rather than leaking raw provider
  exceptions.
- **PII / data retention:** raw transcripts are stored in PostgreSQL for
  audit purposes; no transcript content is logged at the application log
  level, only IDs and status transitions.

See [`docs/security.md`](docs/security.md) for the full checklist.

## Error Handling

- **Retries:** all outbound HTTP calls to Notion/Asana/Jira/Slack and LLM
  providers use `tenacity` with exponential backoff (3 attempts) for
  transient failures (connection errors, rate limits, 5xx).
- **Partial failure isolation:** if Notion page creation fails, the
  pipeline still proceeds to task creation and Slack notification (and vice
  versa) — a single integration outage doesn't block the rest of the
  pipeline; failures are recorded in `audit_log` rather than raised as a
  hard error, except for the LLM step, which is required for everything
  downstream to make sense.
- **Duplicate/invalid input:** duplicate `external_meeting_id` → `409`;
  malformed request body → `422` (FastAPI/Pydantic validation).
- **AI failures:** invalid or unparseable structured output raises
  `LLMProviderError`, surfaced as `502 Bad Gateway` to the caller (n8n),
  which alerts a human in Slack rather than silently dropping the meeting.
- **Workflow failures:** the n8n trigger workflow checks the ingest
  response status and posts to `#automation-alerts` on any non-`202`
  result.

## Monitoring & Observability

- **Logging:** `structlog` emits structured JSON logs for every pipeline
  stage (`meeting_received`, `meeting_summarized`, `notion_page_created`,
  integration failures, etc.), suitable for ingestion by any log
  aggregator (CloudWatch, Datadog, ELK).
- **Audit trail:** `audit_log` is an append-only, queryable record of every
  state transition per meeting — this is the primary tool for answering
  "what happened to meeting X" without grepping logs.
- **Token usage / cost:** not currently instrumented at the per-call level;
  see [Cost Considerations](#cost-considerations) and
  [Future Improvements](#future-improvements).

## Performance

No formal load testing has been performed. The pipeline is I/O-bound
(LLM call + 2-4 external API calls per meeting) and designed for
moderate meeting volume (individual teams, not high-throughput SaaS);
horizontal scaling is straightforward since the service is stateless
aside from PostgreSQL. No benchmark numbers are published here to avoid
presenting unverified figures as fact.

## Cost Considerations

- **LLM cost:** one call per meeting to summarize + extract action items;
  cost scales with transcript length (input tokens) and is provider/
  model-dependent — check current Anthropic/OpenAI pricing pages for
  up-to-date rates.
- **API costs:** Notion, Asana, Jira, and Slack Web API calls are free
  within each platform's standard rate limits for typical team usage.
- **Infrastructure:** one small container (API) + one small PostgreSQL
  instance is sufficient for typical team meeting volume; costs depend on
  the chosen hosting provider.
- **Automation platform:** n8n can be self-hosted (infrastructure cost
  only) or run on n8n Cloud (subscription cost) — this project does not
  assume either.

## Limitations

- No OCR or audio transcription is included — a transcript must already
  exist (e.g. from Zoom/Meet/Fireflies) before this system is invoked.
- No reranking or retrieval step; each meeting is analyzed independently,
  with no cross-meeting memory or knowledge-base search.
- Single-tenant design: one Notion database, one Asana project or Jira
  project, one Slack channel per deployment — multi-team/multi-workspace
  routing is not implemented.
- Not yet deployed to a live environment; no production uptime or
  performance data exists.
- Google Calendar enrichment expects a pre-obtained access token; it does
  not implement the OAuth consent flow itself.
- Approval is currently binary (approve all / reject all) per meeting, not
  per individual action item.

## Future Improvements

- Per-action-item approval/edit before task creation (rather than
  approve/reject the whole batch).
- Token usage and per-meeting cost tracking in the audit log.
- Retrieval over past meetings (RAG) so the assistant can reference
  earlier decisions when summarizing a follow-up meeting.
- Native OAuth flow for Google Calendar instead of a pre-supplied token.
- Multi-tenant routing (per-team Notion database / task project / Slack
  channel) via a lightweight tenant configuration table.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `503` on `/api/v1/meetings/ingest` | `API_KEY` not set on the server | Set `API_KEY` in `.env` and restart |
| `401` on ingest | Missing/incorrect `X-API-Key` header | Confirm the header matches `API_KEY` exactly |
| `409` on ingest | Meeting already processed | Expected behavior — check `GET /api/v1/meetings/{id}` for its current status |
| `502` on ingest | LLM provider error/invalid structured output | Check `ANTHROPIC_API_KEY`/`OPENAI_API_KEY`, provider status, and application logs |
| Notion page missing but meeting succeeded | Notion step failed but pipeline continued (by design) | Check `audit_log` for `notion_page_failed`, verify `NOTION_API_KEY`/`NOTION_DATABASE_ID` and integration permissions |
| Slack button click returns `401` | Signature/timestamp mismatch | Confirm `SLACK_SIGNING_SECRET` matches the Slack app, and server clock is in sync (5-minute replay window) |
| Tasks not created after Approve | Task provider not configured or a per-item failure | Check `TASK_PROVIDER` + provider credentials, and each action item's `status` via `GET /api/v1/meetings/{id}` |

See [`docs/troubleshooting.md`](docs/troubleshooting.md) for more detail.

## Author

**Sohag Gain**
AI Automation Engineer | AI Agent Engineer | AI Solutions Builder | Entrepreneur
Brand: AI Smart Galaxy

- Website: https://sohaggain.com
- GitHub: https://github.com/sohaggain
- LinkedIn: https://www.linkedin.com/in/sohaggain/
- Email: sohaggain650@gmail.com

## License

Released under the [MIT License](LICENSE) — free to use, modify, and
distribute with attribution.
