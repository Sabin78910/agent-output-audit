"""Admin-only audit log: filter, sort and download as CSV."""

import csv
import io
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response
from pydantic import AwareDatetime
from sqlalchemy import Select, func, select

from app.models import AuditLog, User
from app.schemas import Action, AgentName, AuditLogOut, AuditPage, Id, UseCase, UserOut
from app.security import Db, require_role

router = APIRouter(
    prefix="/api/audit-logs", tags=["audit"], dependencies=[Depends(require_role("admin"))]
)

SORT_COLUMNS = {
    "date": AuditLog.created_at,
    "evaluator": AuditLog.actor_username,
    "agent_name": AuditLog.agent_name,
}


def audit_query(
    action: Action | None = None,
    user_id: Id | None = None,
    agent_name: AgentName = None,
    use_case: UseCase = None,
    created_from: AwareDatetime | None = None,
    created_before: AwareDatetime | None = None,
    sort_by: Literal["date", "evaluator", "agent_name"] = "date",
    order: Literal["asc", "desc"] = "desc",
) -> Select[tuple[AuditLog]]:
    """Shared by the table and the CSV, so a download always matches the screen."""
    query = select(AuditLog)
    if action:
        query = query.where(AuditLog.action == action)
    if user_id:
        query = query.where(AuditLog.actor_id == user_id)
    if agent_name:
        query = query.where(AuditLog.agent_name == agent_name)
    if use_case:
        query = query.where(AuditLog.use_case == use_case)
    if created_from:
        query = query.where(AuditLog.created_at >= created_from)
    if created_before:
        query = query.where(AuditLog.created_at < created_before)
    column = SORT_COLUMNS[sort_by]
    direction = column.asc() if order == "asc" else column.desc()
    tie_breaker = AuditLog.id.asc() if order == "asc" else AuditLog.id.desc()
    return query.order_by(direction.nulls_last(), tie_breaker)


AuditQuery = Annotated[Select[tuple[AuditLog]], Depends(audit_query)]


@router.get("")
def list_audit_logs(
    query: AuditQuery,
    db: Db,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0, le=1_000_000_000)] = 0,
) -> AuditPage:
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    items = db.scalars(query.limit(limit).offset(offset)).all()
    return AuditPage(items=[AuditLogOut.model_validate(row) for row in items], total=total)


@router.get("/users", response_model=list[UserOut])
def list_users(db: Db) -> list[User]:
    """Users for the filter dropdown."""
    return db.scalars(select(User).order_by(User.username)).all()


def safe_cell(value: object) -> object:
    # Excel runs cells that start with these characters as formulas.
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


@router.get("/export")
def export_audit_logs(query: AuditQuery, db: Db) -> Response:
    # shortcut: builds the whole file in memory, stream it if the log grows past ~100k rows.
    columns = list(AuditLogOut.model_fields)
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(columns)
    for row in db.scalars(query):
        writer.writerow([safe_cell(getattr(row, column)) for column in columns])
    return Response(
        buffer.getvalue().encode("utf-8-sig"),  # The marker makes Excel read UTF-8 correctly.
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="audit-log.csv"'},
    )
