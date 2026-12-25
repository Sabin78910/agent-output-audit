"""Request and response shapes, including all input limits."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    computed_field,
)


def reject_unusable_text(value: str) -> str:
    # PostgreSQL text cannot hold NUL characters.
    if "\x00" in value:
        raise ValueError("must not contain NUL characters")
    if not value.strip():
        raise ValueError("must not be blank")
    return value


def blank_to_none(value: object) -> object:
    return None if isinstance(value, str) and not value.strip() else value


def short_text(max_length: int):
    return Annotated[
        str,
        StringConstraints(strip_whitespace=True, max_length=max_length),
        AfterValidator(reject_unusable_text),
    ]


# PostgreSQL integer limit: a larger id would be a database error instead of a 404.
Id = Annotated[int, Field(ge=1, le=2_147_483_647)]
AgentName = Annotated[short_text(100) | None, BeforeValidator(blank_to_none)]
UseCase = Annotated[short_text(500) | None, BeforeValidator(blank_to_none)]
Role = Literal["evaluator", "admin"]
Action = Literal[
    "submission.created", "evaluation.created", "evaluation.updated", "evaluation.deleted"
]


class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class LoginIn(BaseModel):
    email: Annotated[str, Field(max_length=255), AfterValidator(reject_unusable_text)]
    password: Annotated[str, Field(max_length=255)]


class UserOut(ReadModel):
    id: int
    username: str
    email: str
    role: Role


class LoginOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserOut


class SubmissionIn(BaseModel):
    # Whitespace is kept, because this is the agent's raw output.
    output: Annotated[str, Field(max_length=2000), AfterValidator(reject_unusable_text)]
    agent_name: AgentName = None
    use_case: UseCase = None
    generated_on: Annotated[date | None, BeforeValidator(blank_to_none)] = None


class EvaluationIn(BaseModel):
    score: Annotated[int, Field(ge=1, le=10)]
    feedback: short_text(300)


class EvaluationOut(ReadModel):
    id: int
    submission_id: int
    evaluator: UserOut
    score: int
    feedback: str
    created_at: datetime


class SubmissionOut(ReadModel):
    id: int
    output: str
    agent_name: str | None
    use_case: str | None
    generated_on: date | None
    submitter: UserOut
    created_at: datetime
    evaluations: list[EvaluationOut]

    @computed_field
    @property
    def average_score(self) -> float | None:
        if not self.evaluations:
            return None
        return round(sum(e.score for e in self.evaluations) / len(self.evaluations), 1)


class SubmissionPage(BaseModel):
    items: list[SubmissionOut]
    total: int


class SubmissionFilters(BaseModel):
    agent_names: list[str]
    use_cases: list[str]


class BulkOut(BaseModel):
    created: int


class AuditLogOut(ReadModel):
    id: int
    created_at: datetime
    action: Action
    actor_username: str
    submission_id: int
    evaluation_id: int | None
    agent_name: str | None
    use_case: str | None
    output: str
    score: int | None
    feedback: str | None


class AuditPage(BaseModel):
    items: list[AuditLogOut]
    total: int
