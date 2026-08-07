"""Unit tests for meeting idempotency (duplicate webhook delivery protection)."""
from unittest.mock import AsyncMock, patch

import pytest

from src.core.exceptions import DuplicateMeetingError
from src.db.models import Meeting, MeetingStatus
from src.schemas.llm_output import MeetingAnalysis
from src.schemas.meeting import MeetingIngestRequest
from src.services.meeting_processor import ingest_meeting


@pytest.mark.asyncio
async def test_ingest_meeting_rejects_duplicate_external_id(db_session):
    existing = Meeting(
        external_meeting_id="dup-001",
        title="Existing meeting",
        attendees=[],
        raw_transcript="...",
        status=MeetingStatus.NOTIFIED,
    )
    db_session.add(existing)
    await db_session.commit()

    request = MeetingIngestRequest(
        external_meeting_id="dup-001",
        title="Duplicate delivery",
        attendees=[],
        transcript="Some transcript text.",
    )

    with pytest.raises(DuplicateMeetingError):
        await ingest_meeting(db_session, request)


@pytest.mark.asyncio
async def test_ingest_meeting_creates_new_meeting_on_first_delivery(db_session):
    fake_analysis = MeetingAnalysis(summary="A short summary.", action_items=[], confidence="medium")

    with patch("src.services.meeting_processor.get_llm_provider") as mock_llm_factory, \
         patch("src.services.meeting_processor.NotionClient") as mock_notion, \
         patch("src.services.meeting_processor.SlackClient") as mock_slack:
        mock_llm = AsyncMock()
        mock_llm.analyze_meeting.return_value = fake_analysis
        mock_llm_factory.return_value = mock_llm

        mock_notion.return_value.create_meeting_page = AsyncMock(
            return_value={"id": "notion-page-id", "url": "https://notion.so/page"}
        )
        mock_slack.return_value.notify_meeting_processed = AsyncMock()

        request = MeetingIngestRequest(
            external_meeting_id="first-001",
            title="First delivery",
            attendees=["Alice"],
            transcript="Alice discussed the roadmap.",
            require_approval=True,
        )
        meeting = await ingest_meeting(db_session, request)

    assert meeting.external_meeting_id == "first-001"
    assert meeting.status == MeetingStatus.PENDING_APPROVAL
    assert meeting.notion_page_url == "https://notion.so/page"
