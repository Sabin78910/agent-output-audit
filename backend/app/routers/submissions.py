"""Upload, bulk upload, list and open AI agent outputs."""

import csv
import io
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, UploadFile
from pydantic import ValidationError
from sqlalchemy import func, select

from app.models import Submission
from app.schemas import (
    AgentName,
    BulkOut,
    Id,
    SubmissionFilters,
    SubmissionIn,
    SubmissionOut,
    SubmissionPage,
    UseCase,
)
from app.security import CurrentUser, Db
from app.services import add_submission

router = APIRouter(prefix="/api/submissions", tags=["submissions"])

MAX_CSV_BYTES = 2_000_000
MAX_CSV_ROWS = 500


@router.post("", status_code=201, response_model=SubmissionOut)
def create_submission(data: SubmissionIn, user: CurrentUser, db: Db) -> Submission:
    submission = add_submission(db, data, user)
    db.commit()
    return submission


@router.get("")
def list_submissions(
    _: CurrentUser,
    db: Db,
    agent_name: AgentName = None,
    use_case: UseCase = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000_000)] = 0,
) -> SubmissionPage:
    query = select(Submission)
    if agent_name:
        query = query.where(Submission.agent_name == agent_name)
    if use_case:
        query = query.where(Submission.use_case == use_case)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    # Bulk rows share one timestamp, so the id decides their order.
    newest_first = query.order_by(Submission.created_at.desc(), Submission.id.desc())
    items = db.scalars(newest_first.limit(limit).offset(offset)).all()
    return SubmissionPage(items=[SubmissionOut.model_validate(s) for s in items], total=total)


@router.get("/filters")
def list_filters(_: CurrentUser, db: Db) -> SubmissionFilters:
    """Values that exist now, for the filter dropdowns."""

    def distinct(column) -> list[str]:
        return db.scalars(select(column).where(column.is_not(None)).distinct().order_by(column)).all()

    return SubmissionFilters(
        agent_names=distinct(Submission.agent_name), use_cases=distinct(Submission.use_case)
    )


def parse_csv(content: bytes) -> list[SubmissionIn]:
    """Validate every row first, so a bad file saves nothing."""
    if len(content) > MAX_CSV_BYTES:
        raise HTTPException(413, "The file is larger than 2 MB.")
    try:
        # utf-8-sig also accepts the marker Excel adds to the start of CSV files.
        text = content.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        columns = reader.fieldnames or []
        rows = list(reader)
    except (UnicodeDecodeError, csv.Error) as error:
        raise HTTPException(422, "The file is not a valid UTF-8 CSV.") from error

    allowed = list(SubmissionIn.model_fields)
    if "output" not in columns or not set(columns) <= set(allowed):
        raise HTTPException(
            422, f"The columns must be: {', '.join(allowed)}. Only output is required."
        )
    if not 1 <= len(rows) <= MAX_CSV_ROWS:
        raise HTTPException(422, f"The file must have 1 to {MAX_CSV_ROWS} rows.")

    submissions, errors = [], []
    for number, row in enumerate(rows, start=1):
        if None in row:  # DictReader puts values beyond the last column here.
            errors.append(f"Row {number}: too many values")
            continue
        try:
            submissions.append(SubmissionIn.model_validate(row))
        except ValidationError as error:
            errors += [f"Row {number}: {e['loc'][0]}: {e['msg']}" for e in error.errors()]
    if errors:
        raise HTTPException(422, "Nothing was saved.\n" + "\n".join(errors[:20]))
    return submissions


@router.post("/bulk", status_code=201)
def bulk_upload(file: UploadFile, user: CurrentUser, db: Db) -> BulkOut:
    submissions = parse_csv(file.file.read(MAX_CSV_BYTES + 1))
    for data in submissions:
        add_submission(db, data, user)
    db.commit()
    return BulkOut(created=len(submissions))


@router.get("/{submission_id}", response_model=SubmissionOut)
def get_submission(submission_id: Id, _: CurrentUser, db: Db) -> Submission:
    submission = db.get(Submission, submission_id)
    if submission is None:
        raise HTTPException(404, "Submission not found.")
    return submission
