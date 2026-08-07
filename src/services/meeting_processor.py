"""
Core orchestration service: the meeting → summary → Notion → tasks → Slack
pipeline described in the project workflow.

Design principles applied here:
  * Idempotency  — a unique constraint on external_meeting_id means a
    duplicate webhook delivery (n8n retries, Slack retries, etc.) cannot
    create a second Notion page or duplicate tasks.
  * Human-in-the-loop — when require_approval is True (default), tasks are
    NOT created in Asana/Jira until a human clicks Approve in Slack.
  * Auditability — every state transition is written to audit_log.
"""
import secrets

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ApprovalNotFoundError, DuplicateMeetingError, IntegrationError, LLMProviderError
from src.core.logging import get_logger
from src.db.models import ActionItem, ActionItemStatus, AuditLog, Meeting, MeetingStatus
from src.integrations.notion_client import NotionClient
from src.integrations.slack_client import SlackClient
from src.integrations.task_client import get_task_client
from src.llm.factory import get_llm_provider
from src.schemas.meeting import MeetingIngestRequest

logger = get_logger(__name__)


async def _log_event(db: AsyncSession, meeting_id, event_type: str, payload: dict | None = None) -> None:
    db.add(AuditLog(meeting_id=meeting_id, event_type=event_type, payload=payload or {}))


async def ingest_meeting(db: AsyncSession, request: MeetingIngestRequest) -> Meeting:
    """Run the full pipeline for a newly received meeting."""

    existing = await db.scalar(select(Meeting).where(Meeting.external_meeting_id == request.external_meeting_id))
    if existing is not None:
        logger.info("duplicate_meeting_ignored", external_meeting_id=request.external_meeting_id)
        raise DuplicateMeetingError(
            f"Meeting {request.external_meeting_id} was already processed (id={existing.id})."
        )

    meeting = Meeting(
        external_meeting_id=request.external_meeting_id,
        title=request.title,
        attendees=request.attendees,
        raw_transcript=request.transcript,
        status=MeetingStatus.RECEIVED,
    )
    db.add(meeting)
    await db.flush()
    await _log_event(db, meeting.id, "meeting_received", {"external_meeting_id": request.external_meeting_id})

    # 1. AI summarization + action item extraction
    try:
        llm = get_llm_provider()
        analysis = await llm.analyze_meeting(request.transcript, request.title, request.attendees)
    except LLMProviderError as exc:
        meeting.status = MeetingStatus.FAILED
        await _log_event(db, meeting.id, "llm_analysis_failed", {"error": str(exc)})
        await db.commit()
        raise

    meeting.summary = analysis.summary
    meeting.status = MeetingStatus.SUMMARIZED
    for extracted in analysis.action_items:
        db.add(
            ActionItem(
                meeting_id=meeting.id,
                title=extracted.title,
                description=extracted.description,
                owner=extracted.owner,
                due_date=extracted.due_date,
                priority=extracted.priority,
                status=ActionItemStatus.PENDING,
            )
        )
    await _log_event(
        db,
        meeting.id,
        "meeting_summarized",
        {"action_item_count": len(analysis.action_items), "confidence": analysis.confidence},
    )

    # 2. Notion knowledge page
    try:
        notion = NotionClient()
        page = await notion.create_meeting_page(request.title, request.attendees, analysis, request.external_meeting_id)
        meeting.notion_page_id = page["id"]
        meeting.notion_page_url = page["url"]
        meeting.status = MeetingStatus.NOTION_CREATED
        await _log_event(db, meeting.id, "notion_page_created", {"page_id": page["id"]})
    except IntegrationError as exc:
        logger.warning("notion_step_failed", error=str(exc))
        await _log_event(db, meeting.id, "notion_page_failed", {"error": str(exc)})

    # 3. Human-in-the-loop gate, then tasks + Slack
    approval_token = secrets.token_urlsafe(24) if request.require_approval else None
    meeting.approval_token = approval_token

    if request.require_approval:
        meeting.status = MeetingStatus.PENDING_APPROVAL
        await _log_event(db, meeting.id, "awaiting_approval")
    else:
        await _create_tasks(db, meeting, analysis.action_items)
        meeting.status = MeetingStatus.TASKS_CREATED

    try:
        slack = SlackClient()
        await slack.notify_meeting_processed(
            meeting_id=str(meeting.id),
            title=request.title,
            analysis=analysis,
            notion_url=meeting.notion_page_url,
            approval_token=approval_token,
        )
        if meeting.status != MeetingStatus.PENDING_APPROVAL:
            meeting.status = MeetingStatus.NOTIFIED
        await _log_event(db, meeting.id, "slack_notified")
    except IntegrationError as exc:
        logger.warning("slack_step_failed", error=str(exc))
        await _log_event(db, meeting.id, "slack_notify_failed", {"error": str(exc)})

    await db.commit()
    await db.refresh(meeting, attribute_names=["action_items"])
    return meeting


async def _create_tasks(db: AsyncSession, meeting: Meeting, extracted_items) -> None:
    """Create tasks in the configured provider (Asana/Jira) for a meeting's action items."""
    if not extracted_items:
        return
    try:
        task_client = get_task_client()
    except IntegrationError as exc:
        logger.warning("task_client_unavailable", error=str(exc))
        await _log_event(db, meeting.id, "task_creation_skipped", {"error": str(exc)})
        return

    result = await db.execute(select(ActionItem).where(ActionItem.meeting_id == meeting.id))
    items = result.scalars().all()

    for db_item in items:
        try:
            from src.schemas.llm_output import ExtractedActionItem

            created = await task_client.create_task(
                ExtractedActionItem(
                    title=db_item.title,
                    description=db_item.description,
                    owner=db_item.owner,
                    due_date=db_item.due_date,
                    priority=db_item.priority,
                ),
                meeting.title,
            )
            db_item.external_task_id = created["id"]
            db_item.external_task_url = created["url"]
            db_item.status = ActionItemStatus.CREATED
        except IntegrationError as exc:
            logger.error("task_creation_failed", item=db_item.title, error=str(exc))
            db_item.status = ActionItemStatus.FAILED
            await _log_event(db, meeting.id, "task_creation_failed", {"item": db_item.title, "error": str(exc)})


async def approve_meeting(db: AsyncSession, meeting_id: str, approval_token: str) -> Meeting:
    meeting = await db.get(Meeting, meeting_id)
    if meeting is None or meeting.approval_token != approval_token:
        raise ApprovalNotFoundError("No matching pending meeting for this approval token.")
    if meeting.status != MeetingStatus.PENDING_APPROVAL:
        return meeting  # already actioned — idempotent no-op

    from src.schemas.llm_output import ExtractedActionItem

    result = await db.execute(select(ActionItem).where(ActionItem.meeting_id == meeting.id))
    items = result.scalars().all()
    extracted = [
        ExtractedActionItem(
            title=i.title, description=i.description, owner=i.owner, due_date=i.due_date, priority=i.priority
        )
        for i in items
    ]
    await _create_tasks(db, meeting, extracted)
    meeting.status = MeetingStatus.TASKS_CREATED
    await _log_event(db, meeting.id, "meeting_approved")
    await db.commit()
    await db.refresh(meeting, attribute_names=["action_items"])
    return meeting


async def reject_meeting(db: AsyncSession, meeting_id: str, approval_token: str) -> Meeting:
    meeting = await db.get(Meeting, meeting_id)
    if meeting is None or meeting.approval_token != approval_token:
        raise ApprovalNotFoundError("No matching pending meeting for this approval token.")
    if meeting.status == MeetingStatus.PENDING_APPROVAL:
        meeting.status = MeetingStatus.REJECTED
        await _log_event(db, meeting.id, "meeting_rejected")
        await db.commit()
    return meeting
