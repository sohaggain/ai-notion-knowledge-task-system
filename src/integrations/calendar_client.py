"""
Google Calendar integration (optional enrichment).

Used to backfill attendee lists and confirm meeting titles when the
inbound webhook only provides a Calendar event ID. Not required for the
core pipeline to function — the ingest endpoint works from transcript +
metadata alone.
"""
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import get_settings
from src.core.exceptions import IntegrationError
from src.core.logging import get_logger

logger = get_logger(__name__)

CALENDAR_API_BASE = "https://www.googleapis.com/calendar/v3"


class GoogleCalendarClient:
    """Thin wrapper around the Calendar v3 REST API.

    Expects an OAuth2 access token to be supplied per-call by the caller
    (e.g. refreshed by an n8n Google Calendar credential) rather than
    managing the OAuth flow itself, keeping this service stateless.
    """

    def __init__(self, access_token: str) -> None:
        if not access_token:
            raise IntegrationError("A Google Calendar access token is required.")
        self._access_token = access_token
        self._calendar_id = get_settings().google_calendar_id

    @retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=8))
    async def get_event(self, event_id: str) -> dict:
        headers = {"Authorization": f"Bearer {self._access_token}"}
        url = f"{CALENDAR_API_BASE}/calendars/{self._calendar_id}/events/{event_id}"
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(url, headers=headers)

        if response.status_code >= 400:
            logger.error("calendar_get_event_failed", status=response.status_code, body=response.text)
            raise IntegrationError(f"Google Calendar lookup failed: {response.status_code} {response.text}")

        data = response.json()
        attendees = [a.get("email", "") for a in data.get("attendees", [])]
        return {"title": data.get("summary", "Untitled meeting"), "attendees": attendees}
