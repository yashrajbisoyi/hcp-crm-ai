# HCP CRM Frontend (React + Redux)

## Setup
```bash
cd frontend
npm install
```

## Run (dev)
```bash
npm run dev
```
Opens on http://localhost:5173 and proxies `/api/*` to the backend at
http://localhost:8000 (see `vite.config.js`). Make sure the backend is running first.

## Notes
- The left "Log HCP Interaction" form fields are intentionally **read-only** — they are only
  ever updated via `applyFormUpdate` in `store/interactionSlice.js`, which is dispatched after
  a successful `/api/chat` response. This enforces the "AI Assistant drives the form" rule.
- Recently changed fields get a brief highlight (`field-highlight` class) so the rep can see
  exactly what the assistant just filled or corrected.
