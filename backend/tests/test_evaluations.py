import pytest


def evaluate(client, headers, submission_id, score=8, feedback="Clear"):
    return client.post(
        f"/api/submissions/{submission_id}/evaluations",
        json={"score": score, "feedback": feedback},
        headers=headers,
    )


def test_each_evaluator_scores_once(client, login, submit):
    submission_id = submit()["id"]
    first = evaluate(client, login("eva"), submission_id, score=8)
    assert first.status_code == 201
    assert first.json()["evaluator"]["username"] == "eva"
    assert first.json()["submission_id"] == submission_id
    assert evaluate(client, login("eva"), submission_id).status_code == 409
    assert evaluate(client, login("ben"), submission_id, score=5).status_code == 201

    submission = client.get(f"/api/submissions/{submission_id}", headers=login("eva")).json()
    assert len(submission["evaluations"]) == 2
    assert submission["average_score"] == 6.5


@pytest.mark.parametrize(
    ("score", "feedback"), [(0, "ok"), (11, "ok"), (5.5, "ok"), (5, ""), (5, "x" * 301)]
)
def test_invalid_evaluation_is_rejected(client, login, submit, score, feedback):
    response = evaluate(client, login("eva"), submit()["id"], score, feedback)
    assert response.status_code == 422


def test_edit_and_delete_keep_the_old_values_in_the_audit_log(client, login, submit):
    submission_id = submit()["id"]
    url = f"/api/evaluations/{evaluate(client, login('eva'), submission_id).json()['id']}"
    change = {"score": 3, "feedback": "Wrong"}

    assert client.put(url, json=change, headers=login("ben")).status_code == 403
    assert client.delete(url, headers=login("ben")).status_code == 403
    assert client.put(url, json=change, headers=login("eva")).json()["score"] == 3
    assert client.delete(url, headers=login("eva")).status_code == 204
    assert client.delete(url, headers=login("eva")).status_code == 404

    log = client.get("/api/audit-logs?order=asc", headers=login("admin")).json()
    assert [(row["action"], row["score"], row["feedback"]) for row in log["items"]] == [
        ("submission.created", None, None),
        ("evaluation.created", 8, "Clear"),
        ("evaluation.updated", 3, "Wrong"),
        ("evaluation.deleted", 3, "Wrong"),
    ]
