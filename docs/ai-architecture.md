# AI Architecture

## Model

- Primary: **Anthropic Claude** (`claude-sonnet-4-6`, configurable via
  `ANTHROPIC_MODEL`), invoked via tool-use with `tool_choice` forced to the
  `record_meeting_analysis` tool — this guarantees the response is a single
  structured tool call rather than free text that would need regex parsing.
- Alternate: **OpenAI** (`gpt-4o-mini`, configurable via `OPENAI_MODEL`),
  invoked via `response_format: json_schema` with `strict: true`.
- Provider selection is a single environment variable (`LLM_PROVIDER`); the
  rest of the application depends only on `BaseLLMProvider.analyze_meeting()`.

## Prompt strategy

- **System prompt** (`prompts/system_prompt.txt`): fixed instructions
  covering extraction rules, prompt-injection resistance, and the
  requirement to only use the provided structured output mechanism.
- **User message:** meeting title + attendees, followed by the transcript
  wrapped in explicit `<transcript>...</transcript>` tags, followed by an
  explicit instruction to treat the transcript as data.

## Context strategy

Each meeting is analyzed independently and statelessly — there is no
cross-meeting memory or conversation history maintained by the LLM client.
This keeps token usage predictable (proportional to a single transcript)
and avoids context leaking between unrelated meetings/teams.

## Structured output

`src/schemas/llm_output.py`:
- `MeetingAnalysis` — `summary`, `key_decisions`, `action_items`, `confidence`
- `ExtractedActionItem` — `title`, `description`, `owner`, `due_date`, `priority`

The exact same Pydantic model is used to (a) generate the JSON schema handed
to the provider and (b) validate the provider's response, so schema drift
between "what we asked for" and "what we accept" is structurally impossible.

## Guardrails

- The model is told to return an empty `action_items` list and
  `confidence: "low"` rather than invent an owner or due date not present
  in the transcript.
- Any tool call / JSON that fails Pydantic validation raises
  `LLMProviderError` and aborts the pipeline (`502`) rather than persisting
  malformed data.

## Evaluation

No formal offline evaluation harness is included in this version. A
reasonable next step (see Future Improvements) is a small labeled set of
sample transcripts with expected action items, scored for extraction
precision/recall, to catch prompt regressions before they reach production.

## Cost awareness

Each meeting triggers exactly one LLM call. Cost is a function of
transcript length (input tokens) and the chosen model; no batching or
caching is performed, since each transcript is unique.
