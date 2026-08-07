"""Unit tests for structured LLM output validation."""
import pytest
from pydantic import ValidationError

from src.schemas.llm_output import ExtractedActionItem, MeetingAnalysis


def test_meeting_analysis_accepts_valid_payload():
    analysis = MeetingAnalysis(
        summary="Team discussed Q3 marketing launch and agreed on next steps.",
        key_decisions=["Increase ad budget from $5k to $8k"],
        action_items=[
            ExtractedActionItem(title="Send landing page copy for review", owner="Mike", due_date="2026-08-13")
        ],
        confidence="high",
    )
    assert analysis.confidence == "high"
    assert analysis.action_items[0].priority == "medium"  # default


def test_meeting_analysis_rejects_invalid_confidence():
    with pytest.raises(ValidationError):
        MeetingAnalysis(summary="x", confidence="extremely-sure")  # not in the allowed literal set


def test_meeting_analysis_defaults_to_empty_lists():
    analysis = MeetingAnalysis(summary="Short meeting, nothing decided.")
    assert analysis.key_decisions == []
    assert analysis.action_items == []


def test_extracted_action_item_requires_title():
    with pytest.raises(ValidationError):
        ExtractedActionItem()
