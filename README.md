# AI Agent Output Evaluation and Audit Platform

Upload AI agent outputs, score them, and keep an audit trail of who did what and when.

**Status:** in progress. Only the project skeleton exists so far.

## Run locally

Needs Python 3.12+, Node 22+ and a running PostgreSQL. No cloud services are used.

### Backend

```bash
createdb agent_audit
createdb agent_audit_test
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

### Frontend (second terminal)

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173

### Tests

```bash
cd backend
source .venv/bin/activate
pytest
```

## AI assistance

An AI coding assistant (Claude Code) wrote the project skeleton: configuration, database
connection, health check and its test, GitHub Actions workflow, frontend setup, base CSS
and the first draft of this README.

## Not implemented yet

Login and roles, submissions, evaluations, audit log, and all frontend pages.
