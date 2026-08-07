"""Unit tests for the Asana/Jira task client strategy factory."""
from unittest.mock import patch

import pytest

from src.core.config import get_settings
from src.core.exceptions import IntegrationError
from src.integrations.task_client import AsanaTaskClient, JiraTaskClient, get_task_client


def test_factory_returns_asana_client_when_configured():
    get_settings.cache_clear()
    with patch.dict("os.environ", {"TASK_PROVIDER": "asana", "ASANA_ACCESS_TOKEN": "t", "ASANA_PROJECT_ID": "p"}):
        get_settings.cache_clear()
        client = get_task_client()
        assert isinstance(client, AsanaTaskClient)
    get_settings.cache_clear()


def test_factory_returns_jira_client_when_configured():
    with patch.dict(
        "os.environ",
        {
            "TASK_PROVIDER": "jira",
            "JIRA_BASE_URL": "https://example.atlassian.net",
            "JIRA_EMAIL": "a@b.com",
            "JIRA_API_TOKEN": "t",
            "JIRA_PROJECT_KEY": "PROJ",
        },
    ):
        get_settings.cache_clear()
        client = get_task_client()
        assert isinstance(client, JiraTaskClient)
    get_settings.cache_clear()


def test_asana_client_fails_closed_without_credentials():
    env = {"TASK_PROVIDER": "asana", "ASANA_ACCESS_TOKEN": "", "ASANA_PROJECT_ID": ""}
    with patch.dict("os.environ", env, clear=False):
        get_settings.cache_clear()
        with pytest.raises(IntegrationError):
            AsanaTaskClient()
    get_settings.cache_clear()
