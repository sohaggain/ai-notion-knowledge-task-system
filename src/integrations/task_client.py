"""
Task management integration.

Abstracts over Asana and Jira behind a common interface (Strategy pattern) so
the rest of the application never branches on which provider is configured.
Select the active provider via the TASK_PROVIDER environment variable.
"""
from abc import ABC, abstractmethod

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import get_settings
from src.core.exceptions import IntegrationError
from src.core.logging import get_logger
from src.schemas.llm_output import ExtractedActionItem

logger = get_logger(__name__)


class BaseTaskClient(ABC):
    @abstractmethod
    async def create_task(self, item: ExtractedActionItem, meeting_title: str) -> dict:
        """Create a task and return {'id': ..., 'url': ...}."""
        raise NotImplementedError


class AsanaTaskClient(BaseTaskClient):
    API_BASE = "https://app.asana.com/api/1.0"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.asana_access_token or not settings.asana_project_id:
            raise IntegrationError("ASANA_ACCESS_TOKEN and ASANA_PROJECT_ID must be configured.")
        self._token = settings.asana_access_token
        self._project_id = settings.asana_project_id

    @retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=8))
    async def create_task(self, item: ExtractedActionItem, meeting_title: str) -> dict:
        payload = {
            "data": {
                "name": item.title,
                "notes": (item.description or "") + f"\n\nSource meeting: {meeting_title}",
                "projects": [self._project_id],
                **({"due_on": item.due_date} if item.due_date else {}),
            }
        }
        headers = {"Authorization": f"Bearer {self._token}"}
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(f"{self.API_BASE}/tasks", headers=headers, json=payload)

        if response.status_code >= 400:
            logger.error("asana_create_task_failed", status=response.status_code, body=response.text)
            raise IntegrationError(f"Asana task creation failed: {response.status_code} {response.text}")

        data = response.json()["data"]
        return {"id": data["gid"], "url": data.get("permalink_url")}


class JiraTaskClient(BaseTaskClient):
    def __init__(self) -> None:
        settings = get_settings()
        if not all([settings.jira_base_url, settings.jira_email, settings.jira_api_token, settings.jira_project_key]):
            raise IntegrationError("JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN, JIRA_PROJECT_KEY must be configured.")
        self._base_url = settings.jira_base_url.rstrip("/")
        self._auth = (settings.jira_email, settings.jira_api_token)
        self._project_key = settings.jira_project_key

    @retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=8))
    async def create_task(self, item: ExtractedActionItem, meeting_title: str) -> dict:
        payload = {
            "fields": {
                "project": {"key": self._project_key},
                "summary": item.title,
                "description": (item.description or "") + f"\n\nSource meeting: {meeting_title}",
                "issuetype": {"name": "Task"},
                **({"duedate": item.due_date} if item.due_date else {}),
            }
        }
        async with httpx.AsyncClient(timeout=15, auth=self._auth) as client:
            response = await client.post(f"{self._base_url}/rest/api/3/issue", json=payload)

        if response.status_code >= 400:
            logger.error("jira_create_task_failed", status=response.status_code, body=response.text)
            raise IntegrationError(f"Jira task creation failed: {response.status_code} {response.text}")

        data = response.json()
        issue_key = data["key"]
        return {"id": issue_key, "url": f"{self._base_url}/browse/{issue_key}"}


def get_task_client() -> BaseTaskClient:
    settings = get_settings()
    if settings.task_provider == "asana":
        return AsanaTaskClient()
    if settings.task_provider == "jira":
        return JiraTaskClient()
    raise IntegrationError(f"Unsupported TASK_PROVIDER: {settings.task_provider}")
