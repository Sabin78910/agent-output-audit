from datetime import timedelta

import pytest

from app import security
from tests.conftest import PASSWORD


def test_login_token_identifies_the_user(client):
    login = client.post("/api/auth/login", json={"email": "Eva@example.com", "password": PASSWORD})
    assert login.status_code == 200

    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.json()["username"] == "eva"
    assert me.json()["role"] == "evaluator"
    assert "hashed_password" not in me.json()


@pytest.mark.parametrize(
    ("email", "password"),
    [("eva@example.com", "wrong"), ("nobody@example.com", PASSWORD), ("eva@example.com", "é" * 60)],
)
def test_bad_login_is_rejected(client, email, password):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 401


def test_missing_broken_and_expired_tokens_are_rejected(client, login, monkeypatch):
    assert client.get("/api/submissions").status_code == 401
    broken = {"Authorization": "Bearer nonsense"}
    assert client.get("/api/submissions", headers=broken).status_code == 401
    monkeypatch.setattr(security, "TOKEN_LIFETIME", timedelta(seconds=-1))
    assert client.get("/api/submissions", headers=login("eva")).status_code == 401


def test_roles_limit_what_users_can_do(client, login, submit):
    submission = submit()
    score = client.post(
        f"/api/submissions/{submission['id']}/evaluations",
        json={"score": 5, "feedback": "ok"},
        headers=login("admin"),
    )
    assert score.status_code == 403
    for path in ("", "/users", "/export"):
        assert client.get(f"/api/audit-logs{path}", headers=login("eva")).status_code == 403
        assert client.get(f"/api/audit-logs{path}", headers=login("admin")).status_code == 200
