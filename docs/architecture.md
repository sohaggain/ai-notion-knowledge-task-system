# Architecture

## Overview

The system is a single stateless FastAPI service backed by PostgreSQL, with
n8n providing only the inbound webhook trigger and failure alerting. All
business logic — AI analysis, Notion/Asana/Jira/Slack integration, the
approval gate — lives in the tested, versioned application code.

## Component Diagram

```mermaid
flowchart LR
    subgraph Trigger
        A[n8n Webhook]
    end
    subgraph API [FastAPI Service]
        B[meetings router]
        C[interactions router]
        D[meeting_processor service]
        E[LLM factory]
        F[Notion client]
        G[Task client - Asana/Jira]
        H[Slack client]
    end
    subgraph Data
        I[(PostgreSQL)]
    end

    A -->|POST /ingest| B --> D
    D --> E
    D --> F
    D --> H
    D --> I
    C --> D
    H -->|button click| C
```

## Why a linear pipeline, not an agent loop

Task creation and knowledge-base writes are business-critical, side-effecting
actions. A deterministic sequence (analyze -> persist -> Notion -> approval
gate -> tasks -> notify) is easier to test exhaustively, reason about under
partial failure, and secure than an open-ended agent that decides its own
next tool call. This mirrors the "predictability over flexibility" principle
used across this portfolio's AI Agent projects.

## Failure isolation

Each external integration step (Notion, Slack, task provider) is wrapped so
that its failure is logged to `audit_log` and does not abort the rest of the
pipeline, except for the LLM analysis step, which is a hard dependency for
every downstream step and does abort the pipeline on failure (`502`).

## Idempotency

`meetings.external_meeting_id` has a unique constraint. `ingest_meeting()`
checks for an existing row before doing any work, so retried webhook
deliveries are rejected early with no side effects.

## Human-in-the-loop

When `require_approval` is true (default), the pipeline stops short of
creating tasks and instead persists a random `approval_token` plus a
`pending_approval` status. Only a signature-verified Slack button click
(via `/api/v1/interactions/slack`) can advance the meeting to
`tasks_created` or `rejected`.
