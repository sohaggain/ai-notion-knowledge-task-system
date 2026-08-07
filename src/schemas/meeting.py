"""API request/response schemas for the meeting ingestion pipeline."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class MeetingIngestRequest(BaseModel):
    external_meeting_id: str = Field(
        ..., description="Stable ID from the source system (Calendar event ID, Zoom meeting ID, etc.)"
    )
    title: str = Field(..., min_length=1, max_length=500)
    attendees: list[str] = Field(default_factory=list)
    transcript: str = Field(..., min_length=1, description="Raw meeting transcript or notes")
    require_approval: bool = Field(
        default=True,
        description="If true, tasks are held for Slack approval before being created in Asana/Jira",
    )


class ActionItemResponse(BaseModel):
    id: str
    title: str
    owner: str | None
    due_date: str | None
    priority: str
    status: str
    external_task_url: str | None


class MeetingResponse(BaseModel):
    id: str
    external_meeting_id: str
    title: str
    status: str
    summary: str | None
    notion_page_url: str | None
    action_items: list[ActionItemResponse]
    created_at: datetime

    class Config:
        from_attributes = True


class MeetingIngestAccepted(BaseModel):
    id: str
    status: str
    message: str


class SlackInteractionAck(BaseModel):
    status: Literal["approved", "rejected", "error"]
    message: str
