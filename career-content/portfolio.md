# Portfolio Entry — sohaggain.com

## Project Title
AI Notion Knowledge & Task System

## One-line description
An AI pipeline that turns meeting transcripts into a Notion knowledge page
and human-approved Asana/Jira tasks, notified over Slack.

## Problem
Meeting notes and follow-up tasks are inconsistently captured — notes go
undocumented and action items get lost between the call and the task
tracker, creating administrative overhead that scales with meeting volume.

## Solution
A FastAPI service ingests a meeting transcript, uses an LLM to produce a
structured summary and action items, writes a Notion knowledge page,
requests one-click human approval over Slack, and — once approved — creates
tracked tasks in Asana or Jira, confirming back in Slack.

## Key Features
- Structured (schema-validated) AI extraction of summaries and action items
- Automatic Notion knowledge page per meeting
- Human-in-the-loop approval via Slack Block Kit before any task is created
- Provider-agnostic LLM (Claude/OpenAI) and task management (Asana/Jira)
- Idempotent ingestion with a full audit trail
- n8n workflow for the inbound trigger; all logic lives in tested code

## Tech Stack
Python, FastAPI, PostgreSQL, SQLAlchemy, Alembic, Anthropic Claude, OpenAI,
Notion API, Asana API, Jira Cloud API, Slack Web API, n8n, Docker, GitHub
Actions, pytest.

## Architecture Summary
n8n webhook trigger → FastAPI ingest endpoint → LLM structured analysis →
PostgreSQL persistence + Notion page creation → Slack approval gate →
(on approval) Asana/Jira task creation → Slack confirmation. See the
[GitHub repository](YOUR_GITHUB_URL) for full architecture diagrams.

## Business Value
Designed to remove manual note-taking and ticket-creation work from every
meeting, reduce the time between a decision being made and a task existing
in the team's tracker, and keep a durable, searchable record of meeting
outcomes in Notion without changing how the team already runs meetings.

## GitHub link
https://github.com/sohaggain/ai-notion-knowledge-task-system (TODO: confirm exact repo URL after upload)

## Live Demo
Live demo: Not publicly deployed yet.

## Demo Video
Demo video will be added after implementation.

## Project Category
Business Automation Project / AI Application

## Difficulty
Flagship

## Skills Demonstrated
AI/LLM structured-output engineering, prompt-injection–aware prompting,
multi-system API integration (Notion, Asana, Jira, Slack), human-in-the-loop
workflow design, idempotent event processing, PostgreSQL schema design,
security (HMAC verification, fail-closed auth), automated testing with
mocked externals, n8n + backend service architecture.
