"""Shared test setup."""

import os

# Must be set before the app is imported, so tests never touch the demo database.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://localhost:5432/agent_audit_test"
)
os.environ["JWT_SECRET"] = "test-secret-that-is-at-least-32-bytes-long"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import User
from app.security import create_token, hash_password

PASSWORD = "Test123!"
PASSWORD_HASH = hash_password(PASSWORD)  # bcrypt is slow, so hash once for all tests.


@pytest.fixture
def db():
    """Fresh tables for each test. Dropping is needed because audit rows cannot be deleted."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        for name, role in [("admin", "admin"), ("eva", "evaluator"), ("ben", "evaluator")]:
            session.add(
                User(
                    username=name,
                    email=f"{name}@example.com",
                    hashed_password=PASSWORD_HASH,
                    role=role,
                )
            )
        session.commit()
        yield session


@pytest.fixture
def client(db):
    """HTTP client that calls the app directly, without a running server."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def login(db):
    """Return request headers for a user, e.g. login("eva")."""

    def headers(username: str) -> dict[str, str]:
        user = db.query(User).filter_by(username=username).one()
        return {"Authorization": f"Bearer {create_token(user)}"}

    return headers


@pytest.fixture
def submit(client, login):
    """Create a submission and return it."""

    def create(user: str = "admin", **fields) -> dict:
        response = client.post(
            "/api/submissions", json={"output": "Hello", **fields}, headers=login(user)
        )
        assert response.status_code == 201, response.text
        return response.json()

    return create
