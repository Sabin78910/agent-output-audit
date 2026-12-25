"""Create the tables, demo users and sample outputs. Safe to run more than once."""

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Submission, User
from app.schemas import SubmissionIn
from app.security import hash_password
from app.services import add_submission

# Demo logins only. They are public in the README.
USERS = [
    ("admin", "admin@example.com", "Admin123!", "admin"),
    ("evaluator1", "evaluator1@example.com", "Eval123!", "evaluator"),
    ("evaluator2", "evaluator2@example.com", "Eval123!", "evaluator"),
]
SAMPLES = [
    SubmissionIn(
        output="Your order shipped on Monday and should arrive within three business days.",
        agent_name="SupportBot",
        use_case="Customer support: order status",
        generated_on="2026-12-20",
    ),
    SubmissionIn(
        output="Revenue grew 12% year over year, driven mainly by renewals.",
        agent_name="ReportWriter",
        use_case="Summarise a quarterly report",
        generated_on="2026-12-21",
    ),
    SubmissionIn(
        output="I cannot confirm that refund. Let me connect you with a person.",
        agent_name="SupportBot",
        use_case="Customer support: refunds",
        generated_on="2026-12-22",
    ),
]


def seed() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for username, email, password, role in USERS:
            if db.scalar(select(User).where(User.email == email)) is None:
                db.add(
                    User(
                        username=username,
                        email=email,
                        hashed_password=hash_password(password),
                        role=role,
                    )
                )
        db.flush()
        if db.scalar(select(Submission.id).limit(1)) is None:
            admin = db.scalar(select(User).where(User.email == USERS[0][1]))
            for sample in SAMPLES:
                add_submission(db, sample, admin)
        db.commit()


if __name__ == "__main__":
    seed()
    print("Database is ready. Demo logins are in the README.")
