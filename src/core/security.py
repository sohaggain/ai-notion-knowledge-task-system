"""
Security helpers: API key authentication for inbound endpoints and
HMAC-based Slack request signature verification.

Fail-closed: any error or missing secret results in a rejected request.
"""
import hashlib
import hmac
import time

from fastapi import Header, HTTPException, Request, status

from src.core.config import get_settings
from src.core.exceptions import InvalidSlackSignatureError


async def verify_api_key(x_api_key: str = Header(default="")) -> None:
    """FastAPI dependency enforcing the ingest API key.

    Fails closed: if API_KEY is not configured on the server, all requests
    are rejected rather than silently allowed through.
    """
    settings = get_settings()
    if not settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Server API key is not configured.",
        )
    if not hmac.compare_digest(x_api_key, settings.api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )


def verify_slack_signature(request_body: bytes, timestamp: str, signature: str) -> None:
    """Verify a Slack interaction payload using the signing secret.

    Raises InvalidSlackSignatureError on any failure (fail-closed). Also
    rejects requests with a timestamp older than 5 minutes to mitigate
    replay attacks.
    """
    settings = get_settings()
    if not settings.slack_signing_secret:
        raise InvalidSlackSignatureError("Slack signing secret is not configured.")

    try:
        if abs(time.time() - float(timestamp)) > 60 * 5:
            raise InvalidSlackSignatureError("Slack request timestamp is stale.")
    except ValueError as exc:
        raise InvalidSlackSignatureError("Invalid Slack timestamp header.") from exc

    basestring = f"v0:{timestamp}:{request_body.decode('utf-8')}"
    computed = "v0=" + hmac.new(
        settings.slack_signing_secret.encode("utf-8"),
        basestring.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(computed, signature):
        raise InvalidSlackSignatureError("Slack signature verification failed.")


async def slack_signature_dependency(request: Request) -> bytes:
    body = await request.body()
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    signature = request.headers.get("X-Slack-Signature", "")
    try:
        verify_slack_signature(body, timestamp, signature)
    except InvalidSlackSignatureError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    return body
