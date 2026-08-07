"""
AI Notion Knowledge & Task System — FastAPI application entrypoint.

Pipeline: Meeting transcript -> AI summary/action items -> Notion knowledge
page -> (optional human approval) -> Asana/Jira tasks -> Slack notification.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from src.api.routes import health, interactions, meetings
from src.core.config import get_settings
from src.core.logging import configure_logging, get_logger

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "application_startup",
        env=settings.app_env,
        llm_provider=settings.llm_provider,
        task_provider=settings.task_provider,
    )
    yield
    logger.info("application_shutdown")


app = FastAPI(
    title="AI Notion Knowledge & Task System",
    description="Turns meeting transcripts into Notion knowledge pages and tracked tasks, with Slack approval.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(meetings.router)
app.include_router(interactions.router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request, exc):  # noqa: ANN001
    logger.error("unhandled_exception", path=str(request.url), error=str(exc))
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})
