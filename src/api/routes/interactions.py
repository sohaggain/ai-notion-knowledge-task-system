"""
Slack interactive-message webhook.

Handles Approve / Reject button clicks from the meeting notification. The
raw body is verified against Slack's HMAC signature before anything else
happens (fail-closed — see src.core.security).
"""
import json
from urllib.parse import parse_qs

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ApprovalNotFoundError
from src.core.security import slack_signature_dependency
from src.db.session import get_db
from src.schemas.meeting import SlackInteractionAck
from src.services.meeting_processor import approve_meeting, reject_meeting

router = APIRouter(prefix="/api/v1/interactions", tags=["interactions"])


@router.post("/slack", response_model=SlackInteractionAck)
async def slack_interaction(
    raw_body: bytes = Depends(slack_signature_dependency),
    db: AsyncSession = Depends(get_db),
) -> SlackInteractionAck:
    form = parse_qs(raw_body.decode("utf-8"))
    payload_raw = form.get("payload", ["{}"])[0]
    payload = json.loads(payload_raw)

    actions = payload.get("actions", [])
    if not actions:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No action in Slack payload.")

    action = actions[0]
    action_id = action.get("action_id")
    meeting_id, _, approval_token = action.get("value", "").partition(":")

    try:
        if action_id == "approve_meeting_tasks":
            await approve_meeting(db, meeting_id, approval_token)
            return SlackInteractionAck(status="approved", message="Tasks created in your task management system.")
        if action_id == "reject_meeting_tasks":
            await reject_meeting(db, meeting_id, approval_token)
            return SlackInteractionAck(status="rejected", message="Action items were not created.")
    except ApprovalNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unknown action_id: {action_id}")
