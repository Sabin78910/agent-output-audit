"""Score a submission, and edit or delete your own score. Every change adds an audit row."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Evaluation, Submission, User
from app.schemas import EvaluationIn, EvaluationOut, Id
from app.security import Db, Evaluator
from app.services import record_event

router = APIRouter(prefix="/api", tags=["evaluations"])


@router.post(
    "/submissions/{submission_id}/evaluations", status_code=201, response_model=EvaluationOut
)
def create_evaluation(
    submission_id: Id, data: EvaluationIn, user: Evaluator, db: Db
) -> Evaluation:
    submission = db.get(Submission, submission_id)
    if submission is None:
        raise HTTPException(404, "Submission not found.")
    evaluation = Evaluation(
        submission_id=submission.id, evaluator_id=user.id, **data.model_dump()
    )
    db.add(evaluation)
    try:
        db.flush()
    except IntegrityError as error:
        raise HTTPException(409, "You have already evaluated this submission.") from error
    record_event(db, "evaluation.created", user, submission, evaluation)
    db.commit()
    return evaluation


def get_own_evaluation(db: Session, evaluation_id: int, user: User) -> Evaluation:
    # Locked, so two changes at once are saved and audited one after the other.
    evaluation = db.scalar(
        select(Evaluation).where(Evaluation.id == evaluation_id).with_for_update(of=Evaluation)
    )
    if evaluation is None:
        raise HTTPException(404, "Evaluation not found.")
    if evaluation.evaluator_id != user.id:
        raise HTTPException(403, "You can only change your own evaluation.")
    return evaluation


@router.put("/evaluations/{evaluation_id}", response_model=EvaluationOut)
def update_evaluation(
    evaluation_id: Id, data: EvaluationIn, user: Evaluator, db: Db
) -> Evaluation:
    evaluation = get_own_evaluation(db, evaluation_id, user)
    evaluation.score = data.score
    evaluation.feedback = data.feedback
    record_event(db, "evaluation.updated", user, evaluation.submission, evaluation)
    db.commit()
    return evaluation


@router.delete("/evaluations/{evaluation_id}", status_code=204)
def delete_evaluation(evaluation_id: Id, user: Evaluator, db: Db) -> None:
    evaluation = get_own_evaluation(db, evaluation_id, user)
    record_event(db, "evaluation.deleted", user, evaluation.submission, evaluation)
    db.delete(evaluation)
    db.commit()
