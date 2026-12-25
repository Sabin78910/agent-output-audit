"""FastAPI entry point: creates the app and its routes."""

from fastapi import FastAPI
from sqlalchemy import text

from app.routers import audit, auth, evaluations, submissions
from app.security import Db

app = FastAPI(title="AI Agent Output Evaluation and Audit Platform")
for module in (auth, submissions, evaluations, audit):
    app.include_router(module.router)


@app.get("/api/health", tags=["health"])
def health(db: Db) -> dict[str, str]:
    """Report ok only if the API can also reach the database."""
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
