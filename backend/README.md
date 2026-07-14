# HCP CRM Backend (FastAPI + LangGraph + Groq)

## Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and set GROQ_API_KEY=<your key from https://console.groq.com/keys>
# optionally set DATABASE_URL to your Postgres/MySQL instance (defaults to local SQLite)
```

## Run

```bash
uvicorn app.main:app --reload --port 8000
```

API docs available at http://localhost:8000/docs

## Key endpoints
- `POST /api/chat` — send a chat message; runs the LangGraph agent, returns the assistant's
  reply plus the updated form state to render on the left panel.
- `GET /api/interactions` — list logged interactions.
- `GET /api/hcps?q=` — search the HCP master table.
- `GET /api/followups` — list follow-up tasks created by the agent.

## Switching database
Set `DATABASE_URL` in `.env`:
- Postgres: `postgresql+psycopg2://user:pass@host:5432/hcp_crm`
- MySQL: `mysql+pymysql://user:pass@host:3306/hcp_crm`

Tables are auto-created on startup via `Base.metadata.create_all`.
