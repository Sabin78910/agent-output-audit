from app.models import Submission, User
from app.seed import SAMPLES, USERS, seed


def test_seed_twice_adds_everything_once(db, client):
    db.query(User).delete()
    db.commit()
    seed()
    seed()
    assert db.query(User).count() == len(USERS)
    assert db.query(Submission).count() == len(SAMPLES)
    for _, email, password, role in USERS:
        login = client.post("/api/auth/login", json={"email": email, "password": password})
        assert login.json()["user"]["role"] == role
