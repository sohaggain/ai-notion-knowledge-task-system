"""
Notion API integration.

Creates a meeting knowledge page inside a configured Notion database,
containing the AI-generated summary, key decisions, and the list of
extracted action items.
"""
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import get_settings
from src.core.exceptions import IntegrationError
from src.core.logging import get_logger
from src.schemas.llm_output import MeetingAnalysis

logger = get_logger(__name__)

NOTION_API_BASE = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"


class NotionClient:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.notion_api_key or not settings.notion_database_id:
            raise IntegrationError("NOTION_API_KEY and NOTION_DATABASE_ID must be configured.")
        self._database_id = settings.notion_database_id
        self._headers = {
            "Authorization": f"Bearer {settings.notion_api_key}",
            "Notion-Version": NOTION_VERSION,
            "Content-Type": "application/json",
        }

    @retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=8))
    async def create_meeting_page(
        self, title: str, attendees: list[str], analysis: MeetingAnalysis, external_meeting_id: str
    ) -> dict:
        decision_blocks = [_bullet(item) for item in analysis.key_decisions] or [
            _paragraph("No explicit decisions recorded.")
        ]
        action_item_blocks = [
            _bullet(
                f"{item.title}"
                + (f" — owner: {item.owner}" if item.owner else "")
                + (f" — due: {item.due_date}" if item.due_date else "")
            )
            for item in analysis.action_items
        ] or [_paragraph("No action items extracted.")]

        children = [
            _heading("Summary"),
            _paragraph(analysis.summary),
            _heading("Key Decisions"),
            *decision_blocks,
            _heading("Action Items"),
            *action_item_blocks,
        ]

        payload = {
            "parent": {"database_id": self._database_id},
            "properties": {
                "Name": {"title": [{"text": {"content": title}}]},
                "Attendees": {"rich_text": [{"text": {"content": ", ".join(attendees)}}]},
                "Source Meeting ID": {"rich_text": [{"text": {"content": external_meeting_id}}]},
            },
            "children": children,
        }

        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(f"{NOTION_API_BASE}/pages", headers=self._headers, json=payload)

        if response.status_code >= 400:
            logger.error("notion_create_page_failed", status=response.status_code, body=response.text)
            raise IntegrationError(f"Notion page creation failed: {response.status_code} {response.text}")

        data = response.json()
        return {"id": data["id"], "url": data.get("url")}


def _heading(text: str) -> dict:
    return {"object": "block", "type": "heading_2", "heading_2": {"rich_text": [{"text": {"content": text}}]}}


def _paragraph(text: str) -> dict:
    return {"object": "block", "type": "paragraph", "paragraph": {"rich_text": [{"text": {"content": text}}]}}


def _bullet(text: str) -> dict:
    return {
        "object": "block",
        "type": "bulleted_list_item",
        "bulleted_list_item": {"rich_text": [{"text": {"content": text}}]},
    }
