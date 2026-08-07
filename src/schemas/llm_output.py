"""
Pydantic schemas describing the structured output requested from the LLM.

These schemas double as the JSON schema handed to the model (via tool use /
structured output) and as the validator for the model's response, so a
malformed or hallucinated response is rejected rather than silently trusted.
"""
from typing import Literal

from pydantic import BaseModel, Field


class ExtractedActionItem(BaseModel):
    title: str = Field(..., description="Short, imperative task title, e.g. 'Send proposal to client'")
    description: str | None = Field(default=None, description="Optional additional context for the task")
    owner: str | None = Field(default=None, description="Name of the person responsible, if stated in the meeting")
    due_date: str | None = Field(default=None, description="ISO-8601 date if a deadline was explicitly mentioned")
    priority: Literal["low", "medium", "high"] = Field(default="medium")


class MeetingAnalysis(BaseModel):
    """The full structured result the LLM must return for a meeting transcript."""

    summary: str = Field(..., description="A concise 3-6 sentence summary of the meeting")
    key_decisions: list[str] = Field(default_factory=list, description="Decisions explicitly made during the meeting")
    action_items: list[ExtractedActionItem] = Field(default_factory=list)
    confidence: Literal["low", "medium", "high"] = Field(
        default="medium",
        description=(
            "Model's self-reported confidence that the transcript contained "
            "enough signal to extract accurate action items"
        ),
    )
