"""Database tables: users, submissions, evaluations, audit_logs."""

from datetime import date, datetime

from sqlalchemy import (
    DDL,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    event,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    """A person who can log in, as either an evaluator or an admin."""

    __tablename__ = "users"
    # Checked here too, so a bug in the API cannot save an unknown role.
    __table_args__ = (CheckConstraint("role IN ('evaluator', 'admin')", name="valid_role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    # Only the bcrypt hash is stored, so a leaked database does not reveal passwords.
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))


class Submission(Base):
    """One AI agent output waiting for, or having received, evaluations."""

    __tablename__ = "submissions"

    id: Mapped[int] = mapped_column(primary_key=True)
    output: Mapped[str] = mapped_column(String(2000))
    agent_name: Mapped[str | None] = mapped_column(String(100), index=True)
    use_case: Mapped[str | None] = mapped_column(String(500))
    generated_on: Mapped[date | None]
    submitter_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    submitter: Mapped[User] = relationship(lazy="joined")
    evaluations: Mapped[list["Evaluation"]] = relationship(
        back_populates="submission", lazy="selectin", order_by="Evaluation.id"
    )


class Evaluation(Base):
    """One evaluator's current score for one submission."""

    __tablename__ = "evaluations"
    __table_args__ = (
        # The database enforces one score per evaluator, even for two requests at once.
        UniqueConstraint("submission_id", "evaluator_id", name="one_evaluation_per_evaluator"),
        CheckConstraint("score BETWEEN 1 AND 10", name="valid_score"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("submissions.id"))
    evaluator_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    score: Mapped[int]
    feedback: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    submission: Mapped[Submission] = relationship(back_populates="evaluations")
    evaluator: Mapped[User] = relationship(lazy="joined")


class AuditLog(Base):
    """Append-only history. Each row copies its values, so later edits cannot change the past."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    action: Mapped[str] = mapped_column(String(30))
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    actor_username: Mapped[str] = mapped_column(String(50))
    submission_id: Mapped[int] = mapped_column(ForeignKey("submissions.id"))
    # Not a foreign key: the history must outlive a deleted evaluation.
    evaluation_id: Mapped[int | None]
    agent_name: Mapped[str | None] = mapped_column(String(100))
    use_case: Mapped[str | None] = mapped_column(String(500))
    output: Mapped[str] = mapped_column(String(2000))
    score: Mapped[int | None]
    feedback: Mapped[str | None] = mapped_column(String(300))


# PostgreSQL itself rejects changes to audit rows, whichever program sends them.
for statement in (
    """
    CREATE OR REPLACE FUNCTION reject_audit_change() RETURNS trigger AS $$
    BEGIN
        RAISE EXCEPTION 'audit_logs is append-only';
    END;
    $$ LANGUAGE plpgsql
    """,
    """
    CREATE TRIGGER audit_logs_append_only
    BEFORE UPDATE OR DELETE OR TRUNCATE ON audit_logs
    FOR EACH STATEMENT EXECUTE FUNCTION reject_audit_change()
    """,
):
    event.listen(AuditLog.__table__, "after_create", DDL(statement))
