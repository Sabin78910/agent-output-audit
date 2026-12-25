"""Writes shared by the API and the seed script. Callers commit, so data and audit save together."""

from sqlalchemy.orm import Session

from app.models import AuditLog, Evaluation, Submission, User
from app.schemas import Action, SubmissionIn


def record_event(
    db: Session,
    action: Action,
    actor: User,
    submission: Submission,
    evaluation: Evaluation | None = None,
) -> None:
    db.add(
        AuditLog(
            action=action,
            actor_id=actor.id,
            actor_username=actor.username,
            submission_id=submission.id,
            agent_name=submission.agent_name,
            use_case=submission.use_case,
            output=submission.output,
            evaluation_id=evaluation.id if evaluation else None,
            score=evaluation.score if evaluation else None,
            feedback=evaluation.feedback if evaluation else None,
        )
    )


def add_submission(db: Session, data: SubmissionIn, submitter: User) -> Submission:
    submission = Submission(**data.model_dump(), submitter=submitter)
    db.add(submission)
    db.flush()  # Gives the submission the id that the audit row needs.
    record_event(db, "submission.created", submitter, submission)
    return submission
