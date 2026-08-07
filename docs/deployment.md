# Deployment

## Docker Compose (single host)

```bash
cp .env.example .env   # fill in production credentials
docker compose up -d --build
docker compose exec api alembic upgrade head
```

This starts the FastAPI service and a PostgreSQL instance with a named
volume. The API's Dockerfile includes a `HEALTHCHECK` hitting `/health`.

## Standalone container

```bash
docker build -t ai-notion-task-system -f docker/Dockerfile .
docker run -d --env-file .env -p 8000:8000 ai-notion-task-system
```

Point `DATABASE_URL` at a managed PostgreSQL instance (RDS, Supabase, etc.)
rather than the bundled `db` service for production use.

## Suggested AWS architecture (not yet implemented)

```mermaid
flowchart LR
    U[n8n / Slack] --> ALB[API Gateway / ALB]
    ALB --> ECS[ECS Fargate service]
    ECS --> RDS[(RDS PostgreSQL)]
    ECS --> CW[CloudWatch Logs]
```

- **ECS Fargate** for the stateless API container
- **RDS PostgreSQL** for the primary database
- **CloudWatch** for log aggregation of the `structlog` JSON output
- **Secrets Manager** for `API_KEY`, LLM/Notion/Asana/Jira/Slack credentials

## Migrations in production

Run `alembic upgrade head` as a release step (CI/CD job or one-off ECS
task) before rolling out a new API version — never on container start, to
avoid concurrent migration races across replicas.

## Current status

This project has not been deployed to a live/public environment. See the
[Project Maturity Level] note in the portfolio content for an honest status
label.
