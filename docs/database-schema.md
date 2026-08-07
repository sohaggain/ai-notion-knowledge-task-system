# Database Schema

## `meetings`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID (PK) | |
| `external_meeting_id` | varchar(255) | **Unique** — idempotency key |
| `title` | varchar(500) | |
| `attendees` | JSON | list of strings |
| `raw_transcript` | text | |
| `summary` | text, nullable | AI-generated |
| `notion_page_id` / `notion_page_url` | varchar, nullable | |
| `status` | enum | `received`, `summarized`, `notion_created`, `pending_approval`, `approved`, `rejected`, `tasks_created`, `notified`, `failed` |
| `approval_token` | varchar(64), nullable, unique | present only while `pending_approval` |
| `created_at` / `updated_at` | timestamptz | |

Index: `ix_meetings_external_meeting_id`.

## `action_items`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID (PK) | |
| `meeting_id` | UUID (FK → meetings.id, `ON DELETE CASCADE`) | |
| `title` | varchar(500) | |
| `description` | text, nullable | |
| `owner` | varchar(255), nullable | |
| `due_date` | varchar(50), nullable | ISO-8601 string if stated in the transcript |
| `priority` | varchar(20) | `low` / `medium` / `high`, default `medium` |
| `external_task_id` / `external_task_url` | varchar, nullable | set once created in Asana/Jira |
| `status` | enum | `pending`, `created`, `skipped`, `failed` |
| `created_at` | timestamptz | |

## `audit_log`

| Column | Type | Notes |
|---|---|---|
| `id` | UUID (PK) | |
| `meeting_id` | UUID (FK → meetings.id, `ON DELETE SET NULL`), nullable | |
| `event_type` | varchar(100) | e.g. `meeting_received`, `notion_page_created`, `task_creation_failed` |
| `payload` | JSON | event-specific detail (error messages, counts, etc.) |
| `created_at` | timestamptz | |

## Portability note

The `id`/foreign-key columns use a custom `GUID` `TypeDecorator`
(`src/db/models.py`) that maps to PostgreSQL's native `UUID` type in
production and to `CHAR(36)` on other backends — this is what allows the
test suite to run against an in-memory SQLite database without requiring a
live PostgreSQL instance, while still using native UUIDs in production.
