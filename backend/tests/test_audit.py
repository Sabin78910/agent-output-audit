import csv
import io
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError


@pytest.mark.parametrize(
    "statement",
    ["UPDATE audit_logs SET output = 'x'", "DELETE FROM audit_logs", "TRUNCATE audit_logs"],
)
def test_database_blocks_audit_changes(db, submit, statement):
    submit()
    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(text(statement))


def test_filter_and_sort(client, login, submit):
    submit(user="eva", output="1", agent_name="Zed")
    submit(user="ben", output="2", agent_name="Ada")
    submit(user="admin", output="3")

    def outputs(**params):
        response = client.get("/api/audit-logs", params=params, headers=login("admin"))
        assert response.status_code == 200, response.text
        return [row["output"] for row in response.json()["items"]]

    assert outputs() == ["3", "2", "1"]
    assert outputs(sort_by="evaluator", order="asc") == ["3", "2", "1"]
    assert outputs(sort_by="agent_name", order="asc") == ["2", "1", "3"]
    assert outputs(agent_name="Zed") == ["1"]
    assert outputs(action="evaluation.created") == []

    users = client.get("/api/audit-logs/users", headers=login("admin")).json()
    ben = next(user["id"] for user in users if user["username"] == "ben")
    assert outputs(user_id=ben) == ["2"]

    now = datetime.now(UTC)
    assert outputs(created_from=(now + timedelta(hours=1)).isoformat()) == []
    assert len(outputs(created_before=(now + timedelta(hours=1)).isoformat())) == 3


def test_csv_matches_the_filters_and_neutralises_formulas(client, login, submit):
    submit(output="=1+1", agent_name="A")
    submit(output="other", agent_name="B")

    response = client.get("/api/audit-logs/export?agent_name=A", headers=login("admin"))
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert [row["output"] for row in rows] == ["'=1+1"]
    assert rows[0]["actor_username"] == "admin"
