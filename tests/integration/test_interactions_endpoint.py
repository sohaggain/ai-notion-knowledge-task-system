"""Integration tests for the Slack interactivity webhook."""
import hashlib
import hmac
import json
import time
import urllib.parse
from unittest.mock import AsyncMock, patch

import pytest

from src.db.models import ActionItem, ActionItemStatus, Meeting, MeetingStatus

SIGNING_SECRET = "test-signing-secret"


def _sign(body: bytes, timestamp: str) -> str:
    basestring = f"v0:{timestamp}:{body.decode('utf-8')}"
    return "v0=" + hmac.new(SIGNING_SECRET.encode(), basestring.encode(), hashlib.sha256).hexdigest()


async def _seed_pending_meeting(db_session):
    meeting = Meeting(
        external_meeting_id="slack-approve-001",
        title="Approval Test Meeting",
        attendees=[],
        raw_transcript="...",
        status=MeetingStatus.PENDING_APPROVAL,
        approval_token="test-token-123",
    )
    db_session.add(meeting)
    await db_session.flush()
    db_session.add(ActionItem(meeting_id=meeting.id, title="Do the thing", status=ActionItemStatus.PENDING))
    await db_session.commit()
    return meeting


@pytest.mark.asyncio
async def test_slack_interaction_rejects_bad_signature(client):
    body = urllib.parse.urlencode({"payload": json.dumps({"actions": []})}).encode()
    timestamp = str(int(time.time()))
    response = await client.post(
        "/api/v1/interactions/slack",
        content=body,
        headers={
            "X-Slack-Request-Timestamp": timestamp,
            "X-Slack-Signature": "v0=invalid",
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_slack_approve_creates_tasks(client, db_session):
    meeting = await _seed_pending_meeting(db_session)

    payload = {
        "actions": [{"action_id": "approve_meeting_tasks", "value": f"{meeting.id}:test-token-123"}]
    }
    body = urllib.parse.urlencode({"payload": json.dumps(payload)}).encode()
    timestamp = str(int(time.time()))
    signature = _sign(body, timestamp)

    with patch("src.services.meeting_processor.get_task_client") as mock_task_factory:
        mock_task_client = AsyncMock()
        mock_task_client.create_task.return_value = {"id": "task-1", "url": "https://app.asana.com/task-1"}
        mock_task_factory.return_value = mock_task_client

        response = await client.post(
            "/api/v1/interactions/slack",
            content=body,
            headers={
                "X-Slack-Request-Timestamp": timestamp,
                "X-Slack-Signature": signature,
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )

    assert response.status_code == 200
    assert response.json()["status"] == "approved"
