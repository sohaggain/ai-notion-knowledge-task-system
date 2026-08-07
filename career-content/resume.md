### AI Notion Knowledge & Task System

AI-powered meeting automation pipeline that converts transcripts into a
Notion knowledge base and approved tasks in Asana/Jira, with Slack-based
human approval.

- Designed and built a FastAPI service implementing a linear AI pipeline
  (transcript → structured LLM analysis → Notion → human approval → task
  creation → Slack notification), choosing a deterministic pipeline over an
  open-ended agent loop for predictability in a business-critical workflow.
- Implemented provider-agnostic LLM (Anthropic Claude / OpenAI) and task
  management (Asana / Jira) integration layers using the strategy pattern,
  so either provider can be swapped via a single environment variable with
  no code changes.
- Enforced human-in-the-loop task creation via Slack Block Kit
  interactive messages, secured with HMAC-SHA256 request signature
  verification and replay-attack protection.
- Built idempotent event processing (unique constraint + pre-check) to make
  duplicate webhook deliveries a safe no-op, and an append-only audit log
  for full pipeline traceability.
- Wrote a pytest suite (unit + integration) covering schema validation,
  idempotency, signature verification, and end-to-end API behavior with all
  external services mocked, achieving a fully green CI pipeline on GitHub
  Actions (lint + test).
