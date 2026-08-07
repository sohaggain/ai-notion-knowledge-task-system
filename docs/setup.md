# Setup Guide

## 1. Clone and install

```bash
git clone https://github.com/sohaggain/ai-notion-knowledge-task-system.git
cd ai-notion-knowledge-task-system
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
```

## 2. Configure environment

```bash
cp .env.example .env
```

Fill in at minimum:
- `API_KEY` (any strong random string you choose)
- `LLM_PROVIDER` + matching API key (`ANTHROPIC_API_KEY` or `OPENAI_API_KEY`)
- `DATABASE_URL` (or use the provided `docker-compose.yml` Postgres service)

Other integrations (Notion, Asana/Jira, Slack, Google Calendar) can be added
incrementally — each integration client fails closed with a clear
`IntegrationError` if its credentials are missing, rather than the whole
service crashing on startup.

## 3. Start PostgreSQL

```bash
docker compose up -d db
```

## 4. Run migrations

```bash
alembic upgrade head
```

## 5. Run the API

```bash
uvicorn src.main:app --reload
```

Visit `http://localhost:8000/docs` for interactive API docs.

## 6. Try the pipeline

```bash
export MEETING_API_KEY=<value of API_KEY in .env>
python scripts/seed_example.py
```

## 7. Configure n8n (optional)

Import `workflows/ai-notion-knowledge-task-system.n8n.json` into your n8n
instance, set the `MEETING_API_BASE_URL` and `MEETING_API_KEY` environment
variables, and point your meeting source's webhook at the imported
workflow's trigger URL.

## 8. Configure Slack interactivity (optional)

In your Slack app configuration, set the Interactivity Request URL to:

```
https://<your-deployed-host>/api/v1/interactions/slack
```

Slack requires this URL to be publicly reachable and to respond within 3
seconds; for local development, use a tunnel (e.g. ngrok) during testing.
