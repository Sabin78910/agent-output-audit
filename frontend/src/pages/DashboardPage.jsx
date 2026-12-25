// Main dashboard: submit outputs, one at a time or by CSV, and browse them newest first.
import { useState } from "react";
import { Link } from "react-router-dom";

import { requestJson, toQuery, useApi } from "../api.js";
import { FilterSelect, formatTime, Message, Pager } from "../components.jsx";

const PAGE_SIZE = 20;

function UploadForm({ title, button, buildRequest, successText, onSaved, children }) {
  const [message, setMessage] = useState({});
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    const form = event.target;
    setBusy(true);
    try {
      const { path, body } = buildRequest(new FormData(form));
      const saved = await requestJson(path, { method: "POST", body });
      form.reset();
      setMessage({ success: successText(saved) });
      onSaved();
    } catch (error) {
      setMessage({ error: error.message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card" onSubmit={submit}>
      <h2>{title}</h2>
      {children}
      <Message {...message} />
      <button disabled={busy}>{button}</button>
    </form>
  );
}

export default function DashboardPage({ user }) {
  const [filters, setFilters] = useState({ agent_name: "", use_case: "" });
  const [offset, setOffset] = useState(0);
  const list = useApi(`/submissions?${toQuery({ ...filters, limit: PAGE_SIZE, offset })}`);
  const options = useApi("/submissions/filters");

  function changeFilter(name, value) {
    setFilters({ ...filters, [name]: value });
    setOffset(0);
  }

  function showNewest() {
    setOffset(0);
    list.reload();
    options.reload();
  }

  return (
    <>
      <h1>Agent outputs</h1>
      <div className="columns">
        <UploadForm
          title="Submit an output"
          button="Submit"
          buildRequest={(form) => ({ path: "/submissions", body: Object.fromEntries(form) })}
          successText={(saved) => `Submission #${saved.id} saved.`}
          onSaved={showNewest}
        >
          <label>
            Raw output (max 2000 characters)
            <textarea name="output" rows="5" maxLength="2000" required />
          </label>
          <label>Agent name (optional)<input name="agent_name" maxLength="100" /></label>
          <label>Use case or prompt (optional)<input name="use_case" maxLength="500" /></label>
          <label>Date of generation (optional)<input name="generated_on" type="date" /></label>
        </UploadForm>
        <UploadForm
          title="Upload many with CSV"
          button="Upload CSV"
          buildRequest={(form) => ({ path: "/submissions/bulk", body: form })}
          successText={(saved) => `${saved.created} submissions saved.`}
          onSaved={showNewest}
        >
          <p>
            Columns: <code>output</code>, <code>agent_name</code>, <code>use_case</code>,{" "}
            <code>generated_on</code> (YYYY-MM-DD). Only <code>output</code> is required. Up to 500
            rows. If one row is wrong, nothing is saved.
          </p>
          <label>CSV file<input name="file" type="file" accept=".csv" required /></label>
        </UploadForm>
      </div>

      <div className="filters">
        <FilterSelect label="Agent" value={filters.agent_name}
          options={options.data?.agent_names ?? []}
          onChange={(value) => changeFilter("agent_name", value)} />
        <FilterSelect label="Use case" value={filters.use_case}
          options={options.data?.use_cases ?? []}
          onChange={(value) => changeFilter("use_case", value)} />
      </div>
      <Message error={list.error || options.error} />
      {list.data && (
        <>
          <div className="table">
            <table>
              <thead>
                <tr>
                  <th>Submitted</th><th>By</th><th>Agent</th><th>Use case</th><th>Output</th>
                  <th>Average</th>
                  {user.role === "evaluator" && <th>Your score</th>}
                  <th><span className="hidden">Open</span></th>
                </tr>
              </thead>
              <tbody>
                {list.data.items.map((submission) => {
                  const mine = submission.evaluations.find((e) => e.evaluator.id === user.id);
                  return (
                    <tr key={submission.id}>
                      <td>{formatTime(submission.created_at)}</td>
                      <td>{submission.submitter.username}</td>
                      <td>{submission.agent_name ?? "–"}</td>
                      <td className="clip">{submission.use_case ?? "–"}</td>
                      <td className="clip">{submission.output}</td>
                      <td>
                        {submission.average_score ?? "–"} ({submission.evaluations.length})
                      </td>
                      {user.role === "evaluator" && <td>{mine ? mine.score : "To review"}</td>}
                      <td>
                        <Link to={`/submissions/${submission.id}`}>
                          {user.role === "evaluator" && !mine ? "Review" : "Open"}
                          <span className="hidden"> submission {submission.id}</span>
                        </Link>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <Pager offset={offset} limit={PAGE_SIZE} total={list.data.total} onChange={setOffset} />
        </>
      )}
    </>
  );
}
