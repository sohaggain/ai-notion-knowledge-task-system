"""Integration tests for the /api/v1/meetings endpoints (mocked externals)."""
from unittest.mock import AsyncMock, patch

import pytest

from src.schemas.llm_output import ExtractedActionItem, MeetingAnalysis


@pytest.mark.asyncio
async def test_ingest_requires_api_key(client):
    response = await client.post(
        "/api/v1/meetings/ingest",
        json={"external_meeting_id": "x", "title": "x", "attendees": [], "transcript": "x"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_ingest_meeting_end_to_end(client, api_headers):
    fake_analysis = MeetingAnalysis(
        summary="Team aligned on Q3 launch plan.",
        key_decisions=["Increase budget to $8k"],
        action_items=[ExtractedActionItem(title="Send copy for review", owner="Mike")],
        confidence="high",
    )

    with patch("src.services.meeting_processor.get_llm_provider") as mock_llm_factory, \
         patch("src.services.meeting_processor.NotionClient") as mock_notion, \
         patch("src.services.meeting_processor.SlackClient") as mock_slack:
        mock_llm = AsyncMock()
        mock_llm.analyze_meeting.return_value = fake_analysis
        mock_llm_factory.return_value = mock_llm
        mock_notion.return_value.create_meeting_page = AsyncMock(
            return_value={"id": "page-1", "url": "https://notion.so/page-1"}
        )
        mock_slack.return_value.notify_meeting_processed = AsyncMock()

        response = await client.post(
            "/api/v1/meetings/ingest",
            headers=api_headers,
            json={
                "external_meeting_id": "e2e-001",
                "title": "Q3 Sync",
                "attendees": ["Mike", "Sarah"],
                "transcript": "Mike will send copy for review by Friday.",
                "require_approval": True,
            },
        )

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "pending_approval"

    get_response = await client.get(f"/api/v1/meetings/{body['id']}", headers=api_headers)
    assert get_response.status_code == 200
    detail = get_response.json()
    assert detail["notion_page_url"] == "https://notion.so/page-1"
    assert len(detail["action_items"]) == 1
    assert detail["action_items"][0]["status"] == "pending"


@pytest.mark.asyncio
async def test_duplicate_ingest_returns_409(client, api_headers):
    fake_analysis = MeetingAnalysis(summary="s", action_items=[], confidence="low")

    with patch("src.services.meeting_processor.get_llm_provider") as mock_llm_factory, \
         patch("src.services.meeting_processor.NotionClient") as mock_notion, \
         patch("src.services.meeting_processor.SlackClient") as mock_slack:
        mock_llm = AsyncMock()
        mock_llm.analyze_meeting.return_value = fake_analysis
        mock_llm_factory.return_value = mock_llm
        mock_notion.return_value.create_meeting_page = AsyncMock(return_value={"id": "p", "url": "https://notion.so/p"})
        mock_slack.return_value.notify_meeting_processed = AsyncMock()

        payload = {
            "external_meeting_id": "dup-e2e-001",
            "title": "Repeat",
            "attendees": [],
            "transcript": "text",
            "require_approval": False,
        }
        first = await client.post("/api/v1/meetings/ingest", headers=api_headers, json=payload)
        second = await client.post("/api/v1/meetings/ingest", headers=api_headers, json=payload)

    assert first.status_code == 202
    assert second.status_code == 409
