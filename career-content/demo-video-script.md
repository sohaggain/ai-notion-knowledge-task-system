# Demo Video Script (target: 3-4 minutes — flagship project)

## 0:00–0:20 — Problem
"Every team meeting produces decisions and action items — but they usually
live in someone's head or a half-finished notes doc, and tasks don't make
it into the tracker until someone remembers to type them in."

## 0:20–0:45 — Architecture
Show the system architecture diagram from the README. Walk through:
transcript in → AI structured analysis → Notion → Slack approval → Asana/Jira
→ Slack confirmation. Mention the deliberate n8n-for-trigger,
FastAPI-for-logic split.

## 0:45–2:30 — Live demo
1. Trigger the pipeline with a sample transcript (`scripts/seed_example.py`
   or a Swagger UI request).
2. Show the Notion page appear with summary/decisions/action items.
3. Show the Slack message with Approve/Reject buttons.
4. Click Approve, show the Slack confirmation.
5. Show the created task in Asana/Jira.
6. Briefly show `GET /api/v1/meetings/{id}` reflecting the final state.

## 2:30–3:15 — Technology
Call out: structured LLM output (not regex-parsed free text), the
provider-agnostic LLM/task-management abstraction, HMAC-verified Slack
approval, idempotent processing, and the automated test suite running in
CI.

## 3:15–3:45 — Business value
"This removes manual note-taking and ticket creation from every meeting,
while keeping a human in the loop before anything lands in the sprint
board."

## 3:45–4:00 — Close
Point to the GitHub repository link and portfolio page for the full
write-up.
