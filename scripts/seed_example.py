"""
Developer convenience script: POST a sample meeting transcript to a locally
running instance of the API to exercise the full pipeline.

Usage:
    python scripts/seed_example.py
"""
import os

import httpx

API_BASE = os.environ.get("MEETING_API_BASE_URL", "http://localhost:8000")
API_KEY = os.environ.get("MEETING_API_KEY", "changeme")

SAMPLE_TRANSCRIPT = """
Sarah: Thanks everyone for joining the Q3 marketing sync. Let's start with the
campaign launch. Mike, where are we on the landing page?
Mike: The landing page is done, just needs final copy review. I'll send it to
Sarah by Thursday.
Sarah: Great, let's aim to launch the campaign next Monday if the review goes
well. Priya, can you set up the analytics dashboard before launch?
Priya: Yes, I'll have the dashboard ready by Friday.
Sarah: Perfect. Last thing — we decided to increase the ad budget from $5k to
$8k for the first two weeks based on last quarter's results.
"""


def main() -> None:
    payload = {
        "external_meeting_id": "demo-meeting-001",
        "title": "Q3 Marketing Sync",
        "attendees": ["Sarah", "Mike", "Priya"],
        "transcript": SAMPLE_TRANSCRIPT.strip(),
        "require_approval": True,
    }
    response = httpx.post(
        f"{API_BASE}/api/v1/meetings/ingest",
        headers={"X-API-Key": API_KEY},
        json=payload,
        timeout=60,
    )
    print(response.status_code, response.json())


if __name__ == "__main__":
    main()
