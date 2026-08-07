"""Meeting ingestion + read endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import DuplicateMeetingError, LLMProviderError
from src.core.security import verify_api_key
from src.db.models import Meeting
from src.db.session import get_db
from src.schemas.meeting import ActionItemResponse, MeetingIngestAccepted, MeetingIngestRequest, MeetingResponse
from src.services.meeting_processor import ingest_meeting

router = APIRouter(prefix="/api/v1/meetings", tags=["meetings"], dependencies=[Depends(verify_api_key)])


def _to_response(meeting: Meeting) -> MeetingResponse:
    return MeetingResponse(
        id=str(meeting.id),
        external_meeting_id=meeting.external_meeting_id,
        title=meeting.title,
        status=meeting.status.value,
        summary=meeting.summary,
        notion_page_url=meeting.notion_page_url,
        action_items=[
            ActionItemResponse(
                id=str(i.id),
                title=i.title,
                owner=i.owner,
                due_date=i.due_date,
                priority=i.priority,
                status=i.status.value,
                external_task_url=i.external_task_url,
            )
            for i in meeting.action_items
        ],
        created_at=meeting.created_at,
    )


@router.post("/ingest", response_model=MeetingIngestAccepted, status_code=status.HTTP_202_ACCEPTED)
async def ingest(payload: MeetingIngestRequest, db: AsyncSession = Depends(get_db)) -> MeetingIngestAccepted:
    try:
        meeting = await ingest_meeting(db, payload)
    except DuplicateMeetingError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"AI analysis failed: {exc}") from exc

    return MeetingIngestAccepted(id=str(meeting.id), status=meeting.status.value, message="Meeting processed.")


@router.get("/{meeting_id}", response_model=MeetingResponse)
async def get_meeting(meeting_id: str, db: AsyncSession = Depends(get_db)) -> MeetingResponse:
    meeting = await db.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found.")
    await db.refresh(meeting, attribute_names=["action_items"])
    return _to_response(meeting)
