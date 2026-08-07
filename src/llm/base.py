"""Provider-agnostic LLM client interface."""
from abc import ABC, abstractmethod

from src.schemas.llm_output import MeetingAnalysis


class BaseLLMProvider(ABC):
    """All LLM providers must implement structured meeting analysis."""

    @abstractmethod
    async def analyze_meeting(self, transcript: str, title: str, attendees: list[str]) -> MeetingAnalysis:
        """Return a validated MeetingAnalysis for the given transcript."""
        raise NotImplementedError
