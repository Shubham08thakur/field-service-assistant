# Field-Service Assistant Chat Agent

A chat agent for field technicians: answers questions grounded in `knowledge.md`,
and performs actions on work orders (`work_orders.json`) via tool calls, with
ownership + status-flow rules enforced in code.

**Stack:** Python (FastAPI) backend using either Gemini from Google AI Studio or the OpenAI API for tool-calling, and a Vite + React frontend.

## Prerequisites

- Python 3.10+
- Node.js 18+
- A Google AI Studio Gemini API key or an OpenAI API key

## Setup

1. Backend env:

   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   cp ../.env.example .env
   # edit backend/.env and set GEMINI_API_KEY=your_key_here
   cd ..
   ```

   Important: do not commit `backend/.env` to GitHub. It is ignored by `.gitignore`.

2. Frontend deps:

   ```bash
   cd frontend
   npm install
   cd ..
   ```

## Run (one command)

From the project root:

```bash
./start.sh
```

This starts the backend on `http://localhost:8000` and the frontend on
`http://localhost:5173`. Open the frontend URL in your browser.

(If you'd rather run them in two terminals: `cd backend && uvicorn main:app --reload --port 8000`
and, separately, `cd frontend && npm run dev`.)

## Notes

- The logged-in technician is whatever `currentUser` is in `backend/data/work_orders.json`
  (currently `tech-ravi` / Ravi Kumar). All ownership checks are relative to that user.
- Conversation state (including which work order was last discussed) is kept
  server-side in memory, keyed by a `session_id` the frontend generates and
  stores in `localStorage`. Restarting the backend clears all sessions and any
  in-memory work-order edits (status changes, notes, escalations) — this is a
  demo data store, not a database.
- API credentials are read from `.env` (not committed). For Gemini, set `LLM_PROVIDER=gemini`
  and `GEMINI_API_KEY=...`; for OpenAI, set `OPENAI_API_KEY=...`.

## Design decisions

See [`DECISIONS.md`](./DECISIONS.md).
