# Changelog

All notable changes to this project are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.0.0] - 2026-08-07

### Added
- Initial release: meeting transcript ingestion pipeline (AI summary → Notion page → optional Slack approval → Asana/Jira tasks → Slack notification).
- FastAPI service with API-key-protected ingest endpoint and Slack-signature-verified interaction endpoint.
- Idempotent meeting processing keyed on `external_meeting_id`.
- Provider-agnostic LLM layer (Anthropic Claude / OpenAI) and task-management layer (Asana / Jira).
- PostgreSQL schema with Alembic migrations and an append-only audit log.
- Unit and integration test suite (pytest, respx-style mocking of all external APIs).
- Docker/Docker Compose setup and GitHub Actions CI (lint + test).
- n8n workflow export for the inbound trigger.
