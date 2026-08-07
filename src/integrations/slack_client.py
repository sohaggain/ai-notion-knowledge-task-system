"""
Slack integration.

Sends the meeting summary as a Block Kit message. When human approval is
required, the message includes interactive Approve/Reject buttons whose
payload carries only the internal meeting ID + a signed approval token
(never task content), and Slack's own request signature is verified on the
way back in (see src.core.security.verify_slack_signature).
"""
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import get_settings
from src.core.exceptions import IntegrationError
from src.core.logging import get_logger
from src.schemas.llm_output import MeetingAnalysis

logger = get_logger(__name__)

SLACK_API_BASE = "https://slack.com/api"


class SlackClient:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.slack_bot_token:
            raise IntegrationError("SLACK_BOT_TOKEN is not configured.")
        self._token = settings.slack_bot_token
        self._channel = settings.slack_notification_channel

    @retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=8))
    async def notify_meeting_processed(
        self,
        meeting_id: str,
        title: str,
        analysis: MeetingAnalysis,
        notion_url: str | None,
        approval_token: str | None,
    ) -> None:
        blocks = [
            {"type": "header", "text": {"type": "plain_text", "text": f"📝 {title}"}},
            {"type": "section", "text": {"type": "mrkdwn", "text": analysis.summary}},
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*Action items:*\n"
                    + "\n".join(f"• {a.title}" + (f" (_{a.owner}_)" if a.owner else "") for a in analysis.action_items)
                    if analysis.action_items
                    else "_No action items extracted._",
                },
            },
        ]
        if notion_url:
            blocks.append(
                {"type": "section", "text": {"type": "mrkdwn", "text": f"<{notion_url}|View full notes in Notion>"}}
            )
        if approval_token:
            blocks.append(
                {
                    "type": "actions",
                    "block_id": "meeting_approval",
                    "elements": [
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "✅ Approve tasks"},
                            "style": "primary",
                            "action_id": "approve_meeting_tasks",
                            "value": f"{meeting_id}:{approval_token}",
                        },
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "❌ Reject"},
                            "style": "danger",
                            "action_id": "reject_meeting_tasks",
                            "value": f"{meeting_id}:{approval_token}",
                        },
                    ],
                }
            )

        await self._post_message(blocks)

    async def post_simple_message(self, text: str) -> None:
        await self._post_message([{"type": "section", "text": {"type": "mrkdwn", "text": text}}])

    async def _post_message(self, blocks: list[dict]) -> None:
        headers = {"Authorization": f"Bearer {self._token}", "Content-Type": "application/json"}
        payload = {"channel": self._channel, "blocks": blocks, "text": "Meeting processed"}
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(f"{SLACK_API_BASE}/chat.postMessage", headers=headers, json=payload)

        body = response.json()
        if response.status_code >= 400 or not body.get("ok", False):
            logger.error("slack_post_failed", status=response.status_code, body=body)
            raise IntegrationError(f"Slack message failed: {body.get('error', 'unknown error')}")
