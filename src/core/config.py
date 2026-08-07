"""
Application configuration.

All configuration is loaded from environment variables (or a local .env file
during development) via pydantic-settings. No secrets are hardcoded.
"""
from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Application
    app_env: str = Field(default="development", alias="APP_ENV")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    api_key: str | None = Field(default=None, alias="API_KEY")

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/notion_task_system",
        alias="DATABASE_URL",
    )

    # LLM
    llm_provider: Literal["anthropic", "openai"] = Field(default="anthropic", alias="LLM_PROVIDER")
    anthropic_api_key: str | None = Field(default=None, alias="ANTHROPIC_API_KEY")
    anthropic_model: str = Field(default="claude-sonnet-4-6", alias="ANTHROPIC_MODEL")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")

    # Notion
    notion_api_key: str | None = Field(default=None, alias="NOTION_API_KEY")
    notion_database_id: str | None = Field(default=None, alias="NOTION_DATABASE_ID")

    # Task provider
    task_provider: Literal["asana", "jira"] = Field(default="asana", alias="TASK_PROVIDER")
    asana_access_token: str | None = Field(default=None, alias="ASANA_ACCESS_TOKEN")
    asana_project_id: str | None = Field(default=None, alias="ASANA_PROJECT_ID")
    asana_workspace_id: str | None = Field(default=None, alias="ASANA_WORKSPACE_ID")

    jira_base_url: str | None = Field(default=None, alias="JIRA_BASE_URL")
    jira_email: str | None = Field(default=None, alias="JIRA_EMAIL")
    jira_api_token: str | None = Field(default=None, alias="JIRA_API_TOKEN")
    jira_project_key: str | None = Field(default=None, alias="JIRA_PROJECT_KEY")

    # Slack
    slack_bot_token: str | None = Field(default=None, alias="SLACK_BOT_TOKEN")
    slack_signing_secret: str | None = Field(default=None, alias="SLACK_SIGNING_SECRET")
    slack_notification_channel: str = Field(default="#meeting-notes", alias="SLACK_NOTIFICATION_CHANNEL")

    # Google Calendar
    google_calendar_credentials_json: str | None = Field(default=None, alias="GOOGLE_CALENDAR_CREDENTIALS_JSON")
    google_calendar_id: str = Field(default="primary", alias="GOOGLE_CALENDAR_ID")


@lru_cache
def get_settings() -> Settings:
    return Settings()
