// Admin only: the full history, with filters, sorting and CSV download.
import { useState } from "react";

import { request, toQuery, useApi } from "../api.js";
import { FilterSelect, formatTime, Message, Pager } from "../components.jsx";

const PAGE_SIZE = 25;
const NO_FILTERS = { action: "", user_id: "", agent_name: "", use_case: "", from: "", to: "" };
const ACTIONS = [
  "submission.created", "evaluation.created", "evaluation.updated", "evaluation.deleted",
];
const SORTABLE = { date: "Date", evaluator: "Evaluator / submitter", agent_name: "Agent" };

// The admin picks local calendar days. The API needs exact times.
function startOfDay(day, addDays = 0) {
  if (!day) return "";
  const date = new Date(`${day}T00:00`);
  date.setDate(date.getDate() + addDays);
  return date.toISOString();
}

export default function AuditPage() {
  const [filters, setFilters] = useState(NO_FILTERS);
  const [sort, setSort] = useState({ sort_by: "date", order: "desc" });
  const [offset, setOffset] = useState(0);
  const [downloadError, setDownloadError] = useState("");

  const { from, to, ...exactFilters } = filters;
  const query = {
    ...exactFilters,
    ...sort,
    created_from: startOfDay(from),
    created_before: startOfDay(to, 1), // Includes the whole "to" day.
  };
  const log = useApi(`/audit-logs?${toQuery({ ...query, limit: PAGE_SIZE, offset })}`);
  const users = useApi("/audit-logs/users");
  const options = useApi("/submissions/filters");

  function changeFilters(next) {
    setFilters(next);
    setOffset(0);
  }

  function sortBy(column) {
    const isReversed = sort.sort_by === column && sort.order === "asc";
    setSort({ sort_by: column, order: isReversed ? "desc" : "asc" });
    setOffset(0);
  }

  // A plain link cannot send the login token, so the file is fetched first.
  async function download() {
    try {
      const response = await request(`/audit-logs/export?${toQuery(query)}`);
      const url = URL.createObjectURL(await response.blob());
      const link = Object.assign(document.createElement("a"), { href: url, download: "audit-log.csv" });
      link.click();
      URL.revokeObjectURL(url);
      setDownloadError("");
    } catch (error) {
      setDownloadError(error.message);
    }
  }

  const select = (name) => ({
    value: filters[name],
    onChange: (value) => changeFilters({ ...filters, [name]: value }),
  });

  return (
    <>
      <h1>Audit log</h1>
      <div className="filters">
        <FilterSelect label="Action" options={ACTIONS} {...select("action")} />
        <FilterSelect label="Evaluator / submitter" {...select("user_id")}
          options={(users.data ?? []).map((u) => ({ value: String(u.id), text: u.username }))} />
        <FilterSelect label="Agent" options={options.data?.agent_names ?? []}
          {...select("agent_name")} />
        <FilterSelect label="Use case" options={options.data?.use_cases ?? []}
          {...select("use_case")} />
        <label>
          From
          <input type="date" value={from}
            onChange={(event) => changeFilters({ ...filters, from: event.target.value })} />
        </label>
        <label>
          To
          <input type="date" value={to}
            onChange={(event) => changeFilters({ ...filters, to: event.target.value })} />
        </label>
        <button type="button" className="secondary" onClick={() => changeFilters(NO_FILTERS)}>
          Clear
        </button>
        <button type="button" onClick={download}>Download CSV</button>
      </div>
      <Message error={log.error || users.error || options.error || downloadError} />
      {log.data && (
        <>
          <div className="table">
            <table>
              <thead>
                <tr>
                  {Object.entries(SORTABLE).map(([column, label]) => {
                    const active = sort.sort_by === column;
                    const direction = sort.order === "asc" ? "ascending" : "descending";
                    return (
                      <th key={column} aria-sort={active ? direction : "none"}>
                        <button type="button" className="sort" onClick={() => sortBy(column)}>
                          {label} {active ? (sort.order === "asc" ? "▲" : "▼") : "↕"}
                        </button>
                      </th>
                    );
                  })}
                  <th>Action</th><th>Submission</th><th>Use case</th><th>Output</th>
                  <th>Score</th><th>Feedback</th>
                </tr>
              </thead>
              <tbody>
                {log.data.items.map((row) => (
                  <tr key={row.id}>
                    <td>{formatTime(row.created_at)}</td>
                    <td>{row.actor_username}</td>
                    <td>{row.agent_name ?? "–"}</td>
                    <td>{row.action}</td>
                    <td>#{row.submission_id}</td>
                    <td className="clip">{row.use_case ?? "–"}</td>
                    <td className="clip" title={row.output}>{row.output}</td>
                    <td>{row.score ?? "–"}</td>
                    <td>{row.feedback ?? "–"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager offset={offset} limit={PAGE_SIZE} total={log.data.total} onChange={setOffset} />
        </>
      )}
    </>
  );
}
