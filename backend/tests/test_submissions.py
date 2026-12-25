import pytest


def upload(client, headers, text):
    content = text if isinstance(text, bytes) else text.encode()
    return client.post(
        "/api/submissions/bulk", files={"file": ("outputs.csv", content)}, headers=headers
    )


def test_list_is_newest_first_and_filterable(client, login, submit):
    submit(output="first", agent_name="A", use_case="x")
    submit(user="eva", output="second", agent_name="B", use_case="x")

    everything = client.get("/api/submissions", headers=login("eva")).json()
    assert [s["output"] for s in everything["items"]] == ["second", "first"]
    assert everything["items"][0]["submitter"]["username"] == "eva"

    only_a = client.get("/api/submissions?agent_name=A&use_case=x", headers=login("eva")).json()
    assert [s["output"] for s in only_a["items"]] == ["first"]
    assert only_a["total"] == 1

    filters = client.get("/api/submissions/filters", headers=login("eva")).json()
    assert filters == {"agent_names": ["A", "B"], "use_cases": ["x"]}


@pytest.mark.parametrize("output", ["", "   ", "x" * 2001, "nul\x00"])
def test_invalid_output_is_rejected(client, login, output):
    response = client.post("/api/submissions", json={"output": output}, headers=login("eva"))
    assert response.status_code == 422


def test_longest_output_and_blank_metadata_are_accepted(submit):
    created = submit(output="x" * 2000, agent_name="  ", generated_on="")
    assert len(created["output"]) == 2000
    assert created["agent_name"] is None
    assert created["generated_on"] is None


def test_unknown_submission_is_404(client, login):
    assert client.get("/api/submissions/999", headers=login("eva")).status_code == 404


def test_bulk_upload_saves_and_audits_every_row(client, login):
    text = '\ufeffoutput,agent_name,generated_on\n"one, with comma",A,2026-12-01\ntwo,,\n'
    response = upload(client, login("eva"), text)
    assert response.json() == {"created": 2}

    log = client.get("/api/audit-logs", headers=login("admin")).json()
    assert [row["output"] for row in log["items"]] == ["two", "one, with comma"]


@pytest.mark.parametrize(
    "text",
    [
        "output\ngood\n" + "x" * 2001 + "\n",
        "output,agent_name\ngood,A\nbad,A,extra\n",
        "agent_name\nA\n",
        "output,agent\ngood,A\n",
        "output\n",
        b"output\n\xff\xfe\n",
    ],
)
def test_bad_bulk_file_saves_nothing(client, login, text):
    assert upload(client, login("eva"), text).status_code == 422
    assert client.get("/api/submissions", headers=login("eva")).json()["total"] == 0
