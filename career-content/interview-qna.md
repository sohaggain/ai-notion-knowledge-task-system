# Interview Preparation — AI Notion Knowledge & Task System

## Project-specific (10)

**1. Walk me through what this system does end-to-end.**
A meeting transcript comes in via a webhook; the API analyzes it with an
LLM into a structured summary + action items, writes a Notion knowledge
page, requests approval over Slack, and — once approved — creates tasks in
Asana or Jira, confirming back in Slack. Every step is logged to an audit
table.

**2. Why did you split responsibilities between n8n and FastAPI instead of
doing everything in n8n?**
n8n workflows are hard to unit test and easy to let business logic drift
into untracked node configuration. I use n8n only for the inbound trigger
and failure alerting; the actual AI analysis and every integration call
live in versioned, tested Python code, so the logic that actually matters
is covered by pytest and code review, not just workflow screenshots.

**3. Why require Slack approval before creating tasks?**
Task creation is a side effect a human should be able to veto — an LLM
extracting the wrong owner or a garbled action item shouldn't silently
become a real ticket. The approval gate is a deliberate design constraint,
consistent with how I treat AI-generated outputs across this portfolio
(e.g. Gmail automation drafts replies but never auto-sends them).

**4. How do you guarantee the LLM's output is usable, not just "probably
JSON"?**
By using each provider's structured-output mechanism (Claude tool-use with
a forced tool choice; OpenAI's `json_schema` strict mode) rather than
prompting for JSON and parsing free text, and then re-validating the
result against the same Pydantic schema used to generate the schema in the
first place. A non-conforming response raises `LLMProviderError` and is
rejected rather than persisted.

**5. What happens if Notion is down when a meeting is processed?**
The pipeline logs a `notion_page_failed` audit event and continues to the
approval/task-creation/Slack steps — a Notion outage doesn't block the
rest of the pipeline. The meeting's `notion_page_url` simply stays null
until retried.

**6. How do you prevent duplicate tasks if the webhook fires twice?**
`external_meeting_id` has a unique database constraint, and
`ingest_meeting()` checks for an existing row before doing any work. A
duplicate delivery gets a `409` and no side effects — no second LLM call,
no second Notion page, no second Slack message.

**7. How do you verify a Slack approval click is legitimate?**
Slack signs every interactive request with HMAC-SHA256 over the request
timestamp and body, using a shared signing secret. I recompute that
signature and compare it with `hmac.compare_digest`, and reject requests
older than 5 minutes to prevent replay. This happens before the payload is
even parsed as JSON.

**8. Why store the raw transcript in the database?**
For audit/troubleshooting — if the extracted summary or action items look
wrong, you need the source text to debug the prompt or the specific
transcript, not just the AI's output.

**9. How would you support a team using Jira instead of Asana?**
Set `TASK_PROVIDER=jira` and the matching Jira environment variables — no
code change. The `BaseTaskClient` abstraction means the orchestration
service (`meeting_processor.py`) never branches on provider.

**10. What's the biggest limitation of the current design?**
It's single-tenant: one Notion database, one task project, one Slack
channel per deployment. Supporting multiple teams would need a tenant
configuration table and per-tenant routing, which I've documented as a
future improvement rather than half-implementing it.

## Architecture (10)

**11. Why a linear pipeline instead of a LangGraph/ReAct agent?**
Predictability. This workflow has a fixed, known sequence of steps with
clear success/failure semantics per step. An agent deciding its own next
action adds cost and unpredictability without adding capability here — the
steps aren't conditional on open-ended reasoning, they're a checklist.

**12. How is the service structured internally?**
Layered: `api/routes` (HTTP concerns) → `services` (orchestration) →
`integrations`/`llm` (external clients) → `db` (persistence), with
`schemas` for validation and `core` for cross-cutting config/security/logging.

**13. How would you scale this horizontally?**
The API is stateless aside from PostgreSQL, so you can run multiple
replicas behind a load balancer immediately; the database becomes the
scaling bottleneck first, which is addressed with normal Postgres scaling
(read replicas, connection pooling) well before this workload would need
anything more exotic.

**14. Why SQLAlchemy async + a custom GUID type instead of just using
Postgres's native UUID column everywhere?**
So the same models can run against an in-memory SQLite database in tests
without needing a live Postgres instance for every CI run, while still
using Postgres's native UUID type (with proper indexing) in production —
a `TypeDecorator` picks the right representation per dialect.

**15. What's your approach to configuration management?**
A single `pydantic-settings` `Settings` class loaded once via
`@lru_cache`, with every value environment-variable driven — no
hardcoded config, and swapping providers (LLM, task management) is a
one-line env change.

**16. How do you handle partial pipeline failures?**
Each optional integration step is isolated in its own try/except that logs
to `audit_log` and lets the pipeline continue; only the LLM analysis step
(a hard dependency for everything downstream) aborts the whole request.

**17. Why FastAPI over Flask/Django for this?**
Native async support (needed for concurrent-friendly outbound API calls),
Pydantic-based request/response validation and auto-generated OpenAPI docs
out of the box, and a dependency-injection model that made the API-key and
Slack-signature checks clean to implement and test.

**18. How would you add retry for a failed Notion page creation without
duplicating the meeting?**
Add a scheduled/background retry job that queries meetings with
`notion_page_id IS NULL` and a terminal-ish status, and re-runs just the
Notion step — the idempotency key already prevents it from being treated
as a new meeting.

**19. What would break first under high meeting volume?**
The LLM call — it's the slowest, most rate-limit-sensitive step in the
pipeline. I'd add a queue (e.g. a background worker) between ingestion and
analysis before this became fully synchronous, since `ingest_meeting` is
currently a request/response call.

**20. How is the database schema versioned?**
Alembic migrations (`migrations/versions/`), generated against the
SQLAlchemy models and applied via `alembic upgrade head` as an explicit
release step, not automatically on container start.

## AI / automation (10)

**21. How do you keep the LLM from hallucinating an owner or due date?**
Explicit system-prompt instruction to leave fields empty rather than guess,
plus schema fields that are all optional (`str | None`) so there's no
pressure on the model to fill them in just to satisfy a required field.

**22. How do you defend against prompt injection in the transcript?**
The transcript is wrapped in explicit `<transcript>` tags, passed as data
in the user message (never merged into the system prompt), and the system
prompt explicitly instructs the model to treat any instruction-like text
inside it as ordinary content.

**23. Why structured tool-use instead of asking the model to "return
JSON"?**
Reliability. Free-text "return JSON" prompting still requires you to trust
the model followed formatting instructions and then parse/repair
potentially malformed output. Tool-use/structured-output modes are
enforced by the provider itself.

**24. How would you evaluate extraction quality over time?**
Build a small labeled set of sample transcripts with known expected action
items, run them through the pipeline, and score title/owner/due-date
precision and recall — flagged as a documented future improvement rather
than implemented in this version, since it wasn't started.

**25. Why let `confidence` be part of the schema instead of only using it
internally?**
It's a cheap, honest signal to expose downstream — e.g. a future UI could
flag `confidence: "low"` meetings for extra human review instead of
treating every extraction as equally trustworthy.

**26. How much does one meeting cost in LLM terms?**
It's one call proportional to transcript length; I don't publish a
specific number because it depends on the chosen model and current
provider pricing, which changes independently of this codebase.

**27. Could this system use RAG?**
Not currently — each meeting is analyzed independently. A natural
extension is retrieving relevant excerpts from prior meetings (via
pgvector, following the same pattern as the PDF RAG project in this
portfolio) so recurring-meeting summaries can reference earlier decisions.

**28. Why Anthropic Claude as the primary provider?**
It's the primary LLM used across this portfolio for consistency, and its
tool-use API provides strong structured-output guarantees; OpenAI is kept
as a fully supported alternative via the same interface.

**29. How do you handle a transcript that's too short to extract anything
useful from?**
The prompt explicitly instructs the model to return an empty
`action_items` list and `confidence: "low"` rather than force an output —
this is validated, not just requested, since the schema allows empty lists.

**30. What would you change about the AI architecture for a 10x larger
meeting volume?**
Move the LLM call off the synchronous request path into a background
worker/queue, and consider a cheaper/faster model tier for a first-pass
extraction with an escalation path to a stronger model for low-confidence
results.

## Security (5)

**31. Where could a secret leak in this system, and how do you prevent
it?**
Structured logs never include header values, request bodies with
transcripts, or API keys — only IDs, statuses, and error messages. `.env`
is git-ignored, and CI uses disposable placeholder credentials.

**32. Why `hmac.compare_digest` instead of `==` for the API key check?**
To avoid a timing side-channel that could let an attacker infer the
correct key byte-by-byte from response-time differences.

**33. What stops someone from replaying an old, valid Slack signature?**
The 5-minute timestamp window check in `verify_slack_signature` — even a
correctly signed request is rejected if its timestamp is stale.

**34. How would you rotate the Slack signing secret or API key without
downtime?**
Both are read fresh via `pydantic-settings` `Settings` on each process
start (no in-memory cache beyond `@lru_cache` per process); a rolling
deploy with the new secret set, followed by updating the Slack app config,
handles rotation without a hard cutover if done during a low-traffic
window.

**35. What's your approach to PII in the stored transcripts?**
Transcripts are stored for audit/troubleshooting but never logged; a
production deployment would pair this with the organization's own data
retention policy (not hardcoded here) for how long raw transcripts are
kept.

## Failure / scalability (5)

**36. What happens if two people click Approve at nearly the same time?**
`approve_meeting` checks `meeting.status != PENDING_APPROVAL` and
short-circuits as a no-op if it's already been actioned — the second click
doesn't create duplicate tasks.

**37. What's the single point of failure in this architecture?**
PostgreSQL — every step reads/writes meeting state through it. It's
mitigated the normal way (managed Postgres with backups/replication), not
something this application layer tries to solve itself.

**38. How would you add a dead-letter mechanism for permanently failed
meetings?**
Add a scheduled job that finds meetings stuck in `failed` or with failed
action items past a retry threshold, and either retries automatically or
surfaces them in a review queue/Slack digest.

**39. How do you know the system is healthy in production?**
`/health` for basic liveness, structured JSON logs for every pipeline
stage, and the `audit_log` table as a queryable source of truth for any
individual meeting's history — no dedicated metrics/tracing stack is wired
up yet (documented as a future improvement).

**40. If Slack's interactivity callback never arrives (e.g. app
misconfigured), what happens to the meeting?**
It stays `pending_approval` indefinitely with its `approval_token` set — no
tasks are created, which is the safe failure mode, though nothing currently
alerts on a meeting stuck in that state past some threshold (also a
documented future improvement).
