# AI-First CRM — HCP Module: "Log Interaction" Screen
## Software Requirements & Design Document

## 1. Objective
Design and implement the **Log Interaction** screen of an AI-first CRM for pharmaceutical
field representatives, where a conversational AI agent — not manual typing — is the primary
mechanism for capturing and correcting Healthcare Professional (HCP) interaction data.

## 2. Screen Layout (matches provided mock)
A split-screen view:
- **Left — Interaction Details Panel**: read-only-by-design form (HCP Name, Interaction Type,
  Date, Time, Attendees, Topics Discussed, Materials Shared/Samples Distributed, Sentiment).
  Fields only change when the AI Assistant applies a form update.
- **Right — AI Assistant Panel**: chat interface. The rep describes what happened in plain
  English; the assistant extracts structured data, calls tools, and mutates the left form.

## 3. Tech Stack (as mandated)
| Layer | Choice |
|---|---|
| Frontend | React 18 + Redux Toolkit |
| Backend | Python + FastAPI |
| AI Orchestration | LangGraph (explicit `StateGraph`, not a prebuilt agent) |
| LLM | Groq — `gemma2-9b-it` (primary agent loop), `llama-3.3-70b-versatile` (deeper reasoning, e.g. next-best-action) |
| Database | PostgreSQL / MySQL via SQLAlchemy (SQLite fallback for local/dev) |
| Font | Google Inter |

## 4. Role of the LangGraph Agent
The LangGraph agent is the **sole controller of the form state**. It sits between the chat
input and the CRM database, and is responsible for:
1. **Interpreting** free-text/voice-transcribed rep input into structured HCP-interaction data.
2. **Deciding** which of its 5 tools to invoke (create vs. edit vs. look up vs. schedule vs.
   recommend) based on conversational context (e.g., whether an interaction already exists
   in this session).
3. **Mutating shared state** (`form_state`) that the FastAPI layer returns to the React/Redux
   store, so the left panel visually updates without the rep ever touching it.
4. **Persisting** the resulting record(s) to the relational database (Interaction, HCP,
   FollowUpTask tables) and maintaining conversational memory per session (`ChatSession`).
5. **Looping**: after a tool executes, control returns to the agent node so it can either
   call another tool (chained actions, e.g. log → suggest next-best-action) or produce a
   final natural-language confirmation to the rep.

Graph shape:
```
START -> agent -> (conditional) -> tools -> agent -> ... -> END
```
`agent` = Groq LLM bound with tool schemas (`llm.bind_tools([...])`).
`tools` = executes requested tool(s), applies DB + form_state side effects, returns
ToolMessages so the LLM can compose its reply.

## 5. The 5 LangGraph Tools

### 5.1 `log_interaction` (mandatory)
Creates a **new** interaction record from a natural-language description.
- Input (LLM-extracted args): `hcp_name`, `interaction_type`, `interaction_date`,
  `interaction_time`, `attendees`, `topics_discussed`, `sentiment`, `materials_shared`.
- The LLM performs **entity extraction** (HCP name, materials, sentiment classification) and
  **date normalization** (e.g. "today" → ISO date, using the current date injected into the
  system prompt).
- Side effects: merges extracted fields into shared `form_state` (driving the left panel),
  attempts to resolve the HCP against the `hcps` table, and writes a new `Interaction` row
  with `status="logged"`.
- Example: *"Today I met with Dr. Smith and discussed Product X efficiency. Sentiment was
  positive, and I shared the brochures."* → HCP Name=Dr. Smith, Date=today, Sentiment=Positive,
  Materials Shared=[Brochures].

### 5.2 `edit_interaction` (mandatory)
Modifies **only** the fields the rep explicitly corrects, on the currently active interaction.
- All parameters are optional and default to `null`; the LLM is instructed to omit any field
  that isn't being changed, so `edit_interaction` never clobbers untouched data.
- Side effects: updates `form_state` for just the changed keys, and — if the interaction was
  already persisted — updates the corresponding `Interaction` row (`status="edited"`).
- Example: *"Sorry, the name was actually Dr. John, and the sentiment was negative."* → only
  `hcp_name` and `sentiment` change; date/topics/materials are untouched.

### 5.3 `search_hcp`
Resolves/validates an HCP name against the CRM's master `hcps` table (fuzzy match), returning
specialty/institution and auto-filling a verified name onto the form. Prevents typo'd or
duplicate HCP records and supports the "Attendees"/HCP-search affordance shown in the mock.

### 5.4 `schedule_followup`
Creates a `FollowUpTask` (action, due date, notes) linked to the interaction — e.g. "schedule
a meeting next week" or "send the clinical study PDF". Powers the assistant's proactive
"Would you like me to suggest a specific follow-up action?" behavior seen in the mock.

### 5.5 `suggest_next_best_action`
Uses the larger reasoning model (`llama-3.3-70b-versatile`) to analyze the just-logged
interaction plus the HCP's recent interaction history from the database, and proposes 1–2
concrete, compliant next actions (e.g., schedule a follow-up, share a specific resource).
Demonstrates a second, heavier LLM call layered on top of the fast primary tool-routing model.

## 6. Data Model (simplified)
- `hcps(id, name, specialty, institution, email, phone)`
- `interactions(id, hcp_id, hcp_name, interaction_type, interaction_date, interaction_time,
  attendees[json], topics_discussed, sentiment, materials_shared[json], status, timestamps)`
- `followup_tasks(id, interaction_id, hcp_name, action, due_date, notes, status)`
- `chat_sessions(id, messages[json], form_state[json], interaction_id)` — per-session memory
  so the agent can distinguish "log a new interaction" vs. "edit the current one".

## 7. Key Interaction Flows
1. **Log via chat**: rep types a summary → `log_interaction` fires → left form populates →
   assistant confirms → optionally offers `suggest_next_best_action`.
2. **Edit via chat**: rep corrects a detail → `edit_interaction` fires → only the corrected
   field(s) visibly update (highlighted briefly in the UI) → assistant confirms precisely
   what changed.
3. **HCP verification**: ambiguous/new name mentioned → `search_hcp` resolves or flags it as
   new before/while logging.
4. **Follow-up**: rep accepts a suggested action or asks to schedule one → `schedule_followup`
   persists a task, visible in a follow-ups list.

## 8. Non-Functional Notes
- The left form is intentionally rendered as read-only inputs — all writes flow through
  `/api/chat` → LangGraph → Redux `applyFormUpdate`, satisfying the "must not fill the form
  manually" requirement.
- `GROQ_API_KEY` is read from environment/`.env` — never hardcoded.
- Database layer uses SQLAlchemy so swapping `DATABASE_URL` between Postgres and MySQL
  requires no code changes (only driver + connection string).
