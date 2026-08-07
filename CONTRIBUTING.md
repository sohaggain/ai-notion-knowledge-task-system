# Contributing

This is a personal portfolio project by Sohag Gain (AI Smart Galaxy), but the
usual engineering hygiene applies if you fork or extend it.

## Local setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # fill in the values you have; leave the rest blank
docker compose up -d db
alembic upgrade head
uvicorn src.main:app --reload
```

## Before opening a PR

```bash
ruff check src tests
pytest -v
```

## Commit style

Use short, imperative commit messages (`Add Jira task client`, `Fix Slack
signature timestamp check`). Group unrelated changes into separate commits.

## Code standards

- Type hints on all new functions.
- No secrets, tokens, or real credentials in code, tests, or fixtures.
- New integrations should follow the existing pattern: a thin `httpx`-based
  client class, `tenacity` retries on transient failures, and a custom
  `IntegrationError` on non-retryable failures.
