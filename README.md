# FlowCandor

Evidence-based visibility into remote engineering teams, without surveillance. Product scope:
[`docs/PRD.md`](docs/PRD.md). Working rules for contributors and Claude Code: [`CLAUDE.md`](CLAUDE.md).

## Current module: CEO Overview (client preview)

The CEO Overview runs on **generated sample data**, labelled as such in the API and in the UI. It is not real
GitHub, Jira or employee activity. No external services are connected.

```
backend/    FastAPI service: sample-data repository, overview service, /api/v1 endpoints, pytest suite
frontend/   Next.js + React + Recharts dashboard, Vitest + React Testing Library suite
```

### Run it locally (Windows, from the project root)

Prerequisites: Python 3.13 and Node.js 20.9+ (24 is used here). Dependencies are installed inside the project.
Package caches stay on the E: drive.

1. **Backend** (terminal 1)
   ```
   cd backend
   python -m venv .venv
   .venv\Scripts\python -m pip install --no-cache-dir -r requirements-dev.txt
   .venv\Scripts\python -m uvicorn app.main:app --port 8000
   ```
2. **Frontend** (terminal 2)
   ```
   cd frontend
   npm install
   npm run dev
   ```
3. Open **http://localhost:3000**.

For a presentation, use the production build instead of `npm run dev`: `npm run build`, then `npm start`.
The frontend forwards `/api/*` to the backend at `FLOWCANDOR_API_URL` (default `http://127.0.0.1:8000`).

### Tests

```
cd backend   &&  .venv\Scripts\python -m pytest
cd frontend  &&  npm test  &&  npm run typecheck  &&  npm run build
```
