# AI-First CRM — HCP Module: Log Interaction Screen

A working replica of the provided mock: a split-screen "Log HCP Interaction" screen where the
**left form is driven entirely by an AI Assistant chat panel on the right**, backed by a
LangGraph agent calling Groq-hosted LLMs.

```
hcp-crm-ai/
├── backend/            FastAPI + LangGraph + Groq + SQLAlchemy (Postgres/MySQL/SQLite)
│   └── app/
│       ├── agent/      LangGraph state graph, tools, Groq LLM wrapper
│       ├── routers/    /api/chat, /api/interactions, /api/hcps, /api/followups
│       ├── models.py   SQLAlchemy models (HCP, Interaction, FollowUpTask, ChatSession)
│       └── main.py     FastAPI app entrypoint
├── frontend/           React 18 + Redux Toolkit, Google Inter font
│   └── src/
│       ├── components/ InteractionForm.jsx (left), ChatPanel.jsx (right)
│       ├── store/      interactionSlice.js, chatSlice.js
│       └── api/        axios client
└── docs/
    └── SRS.md          Full design doc: agent role + the 5 LangGraph tools
```

## Quick start

**1. Backend**
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env      # add your GROQ_API_KEY from https://console.groq.com/keys
uvicorn app.main:app --reload --port 8000
```

**2. Frontend**
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

## How it satisfies the brief
- **Split-screen replica** of the mock: left = Interaction Details form, right = AI Assistant.
- **Form is never filled manually** — inputs are read-only; all values come from Redux state
  updated by `applyFormUpdate`, dispatched only after the LangGraph agent's tool calls run.
- **5 LangGraph tools**, all LLM-driven (see `backend/app/agent/tools.py` and `docs/SRS.md`):
  1. `log_interaction` (mandatory) — NL → structured record, via LLM entity extraction.
  2. `edit_interaction` (mandatory) — targeted field corrections only.
  3. `search_hcp` — resolves/validates HCP identity against the DB.
  4. `schedule_followup` — creates next-step tasks.
  5. `suggest_next_best_action` — reasoning-model recommendation using interaction history.
- **LangGraph** `StateGraph` (`backend/app/agent/graph.py`) explicitly implements the
  agent ⇄ tools loop — not hardcoded if/else logic.
- **Groq LLMs**: `gemma2-9b-it` drives the main tool-calling loop; `llama-3.3-70b-versatile`
  powers the deeper `suggest_next_best_action` reasoning call.
- **Stack**: React+Redux, FastAPI, LangGraph, Groq, SQLAlchemy (Postgres/MySQL/SQLite), Inter.

See `docs/SRS.md` for the full design rationale and data model.
