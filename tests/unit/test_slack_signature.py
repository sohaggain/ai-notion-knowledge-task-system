"""Unit tests for Slack request signature verification (fail-closed security)."""
import hashlib
import hmac
import time

import pytest

from src.core.exceptions import InvalidSlackSignatureError
from src.core.security import verify_slack_signature

SECRET = "test-signing-secret"


def _sign(body: bytes, timestamp: str, secret: str = SECRET) -> str:
    basestring = f"v0:{timestamp}:{body.decode('utf-8')}"
    return "v0=" + hmac.new(secret.encode(), basestring.encode(), hashlib.sha256).hexdigest()


def test_valid_signature_passes():
    body = b"payload=%7B%7D"
    timestamp = str(int(time.time()))
    signature = _sign(body, timestamp)
    verify_slack_signature(body, timestamp, signature)  # should not raise


def test_tampered_body_is_rejected():
    body = b"payload=%7B%7D"
    timestamp = str(int(time.time()))
    signature = _sign(body, timestamp)
    with pytest.raises(InvalidSlackSignatureError):
        verify_slack_signature(b"payload=tampered", timestamp, signature)


def test_stale_timestamp_is_rejected():
    body = b"payload=%7B%7D"
    old_timestamp = str(int(time.time()) - 60 * 10)
    signature = _sign(body, old_timestamp)
    with pytest.raises(InvalidSlackSignatureError):
        verify_slack_signature(body, old_timestamp, signature)


def test_wrong_secret_is_rejected():
    body = b"payload=%7B%7D"
    timestamp = str(int(time.time()))
    signature = _sign(body, timestamp, secret="wrong-secret")
    with pytest.raises(InvalidSlackSignatureError):
        verify_slack_signature(body, timestamp, signature)
