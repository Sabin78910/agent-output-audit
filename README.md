# AI Agent Output Evaluation and Audit Platform

Upload AI agent outputs, score them, and keep an audit trail of who did what and when.

- **Backend:** Python, FastAPI, SQLAlchemy
- **Database:** PostgreSQL
- **Frontend:** React, Vite

Everything runs locally. No cloud services are used.

## Demo logins

| Role | Email | Password |
|---|---|---|
| Admin | `admin@example.com` | `Admin123!` |
| Evaluator | `evaluator1@example.com` | `Eval123!` |
| Evaluator | `evaluator2@example.com` | `Eval123!` |

## Run locally

You need Python 3.12+, Node 22+ and a running PostgreSQL.

### 1. Backend

```bash
createdb agent_audit
createdb agent_audit_test
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m app.seed
uvicorn app.main:app --reload
```

If your PostgreSQL needs a username and password, put them in `DATABASE_URL` in `backend/.env`.
`python -m app.seed` creates the tables, the demo logins and three sample outputs.

### 2. Frontend, in a second terminal

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and use a demo login.

### Tests

```bash
cd backend
source .venv/bin/activate
pytest
```

The tests use the separate `agent_audit_test` database and delete its tables on each run. To use
another database, set `TEST_DATABASE_URL`. GitHub Actions runs the same tests on every push.

## Who can do what

| | Evaluator | Admin |
|---|---|---|
| Submit outputs, one at a time or by CSV | Yes | Yes |
| Browse and filter outputs, and see their scores | Yes | Yes |
| Score an output, once each | Yes | No |
| Edit or delete their own score | Yes | No |
| View, filter, sort and download the audit log | No | Yes |

## Use the main features

1. **Submit:** log in as anyone and fill in "Submit an output", or upload a CSV.
2. **Evaluate:** log in as an evaluator, choose **Review** on an output, then give a score from 1 to
   10 and feedback. Come back to the same page to edit or delete your score.
3. **Audit:** log in as the admin and open **Audit log**. Filter it, click a column heading to sort,
   and choose **Download CSV**. The file contains every row that matches the filters.

Example file for the CSV upload. Only `output` is required, and one bad row stops the whole file:

```csv
output,agent_name,use_case,generated_on
"Your order has shipped.",SupportBot,Order status,2026-12-20
```

### Use the API directly

Interactive docs are at http://localhost:8000/docs. To get a token:

```bash
curl -s http://localhost:8000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email": "admin@example.com", "password": "Admin123!"}'
```

Send it as `Authorization: Bearer <access_token>`, or paste it into **Authorize** in the docs. It
works for 8 hours.

| Method | Path | Role |
|---|---|---|
| POST | `/api/auth/login` | Anyone |
| GET | `/api/auth/me` | Logged in |
| GET, POST | `/api/submissions` | Logged in |
| GET | `/api/submissions/{id}`, `/api/submissions/filters` | Logged in |
| POST | `/api/submissions/bulk` | Logged in |
| POST | `/api/submissions/{id}/evaluations` | Evaluator |
| PUT, DELETE | `/api/evaluations/{id}` | Evaluator, own only |
| GET | `/api/audit-logs`, `/api/audit-logs/export`, `/api/audit-logs/users` | Admin |

## Where things are

| Path | What it holds |
|---|---|
| `backend/app/models.py` | Tables, and the trigger that protects the audit log |
| `backend/app/schemas.py` | Request and response shapes, input limits |
| `backend/app/security.py` | bcrypt, JWT and role checks |
| `backend/app/services.py` | Saving a submission and writing audit rows |
| `backend/app/routers/` | API endpoints |
| `backend/app/seed.py` | Demo logins and sample outputs |
| `backend/tests/` | Backend tests |
| `frontend/src/pages/` | Login, dashboard, evaluation and audit pages |
| `frontend/src/api.js` | Calls to the backend |
| `.github/workflows/backend-tests.yml` | CI |

## Design decisions

- **The audit log is append-only.** A PostgreSQL trigger rejects `UPDATE`, `DELETE` and `TRUNCATE`
  on `audit_logs`, even if the API has a bug. A database owner could still remove the trigger, so
  production should use a separate database account with fewer rights.
- **Audit rows copy their values.** Editing or deleting a score leaves the old rows as they were.
- **Data and audit row are saved in one transaction.** Neither can exist without the other.
- **One score per evaluator per output** is a database constraint, so two requests at the same
  moment cannot create two scores.
- **Roles are checked in the backend on every request.** The frontend only hides what a role cannot
  use.
- **CSV downloads are safe to open in Excel.** Cells that look like formulas get a leading `'`.

## AI assistance

An AI coding assistant (Claude Code) wrote most of this project: the backend, frontend, tests, CI
workflow and this README. The repository owner set the requirements and made the main product
decisions: the fields of the users table, bcrypt for passwords, seeded demo users, and which role
can submit, score and view the audit log.

## Not implemented

- Registration, password reset and user management. Users come from the seed script.
- Login rate limiting, and cancelling a token before it expires. Logging out only removes it from
  the browser.
- Database migrations. Tables are created by the seed script, so changing a table needs a new
  database.
- Automated frontend tests.
