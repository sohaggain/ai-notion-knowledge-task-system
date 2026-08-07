🚀 New project: AI Notion Knowledge & Task System

Meetings generate decisions and action items — but notes and follow-up
tasks are often inconsistent or forgotten entirely. I built an automation
pipeline that fixes that.

🔧 What it does:
Meeting transcript → AI-generated summary & action items (structured,
schema-validated output) → automatic Notion knowledge page → Slack approval
step → tasks created in Asana/Jira → Slack confirmation.

🧠 Engineering highlights:
• Provider-agnostic LLM layer (Claude / OpenAI) and task-management layer
  (Asana / Jira) — swap providers via one env var
• Human-in-the-loop approval enforced with HMAC-verified Slack requests
• Idempotent processing + full audit trail in PostgreSQL
• n8n handles the trigger; all business logic lives in a tested FastAPI
  service (pytest, GitHub Actions CI)

🛠️ Stack: Python, FastAPI, PostgreSQL, Anthropic Claude, Notion API,
Asana/Jira APIs, Slack API, n8n, Docker

🔗 GitHub: YOUR_GITHUB_URL
🎥 Demo: to be added after implementation

#AIAutomation #AIAgents #FastAPI #Notion #Automation #AISmartGalaxy
