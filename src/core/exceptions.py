"""Domain-level exceptions."""


class AppError(Exception):
    """Base application error."""


class DuplicateMeetingError(AppError):
    """Raised when a meeting has already been processed (idempotency guard)."""


class LLMProviderError(AppError):
    """Raised when the LLM provider fails to produce a usable response."""


class IntegrationError(AppError):
    """Raised when an upstream integration (Notion/Asana/Jira/Slack) fails."""


class InvalidSlackSignatureError(AppError):
    """Raised when a Slack interaction request fails signature verification."""


class ApprovalNotFoundError(AppError):
    """Raised when an approval token does not correspond to a known meeting."""
