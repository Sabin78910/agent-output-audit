// One submission. Evaluators score it here, and can edit or delete their own score.
import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { request, useApi } from "../api.js";
import { formatTime, Message } from "../components.jsx";

function EvaluationForm({ submissionId, evaluation, onSaved }) {
  const [message, setMessage] = useState({});
  const [busy, setBusy] = useState(false);

  async function send(path, options) {
    setBusy(true);
    try {
      await request(path, options);
      setMessage({ success: "Saved." });
      onSaved();
    } catch (error) {
      setMessage({ error: error.message });
    } finally {
      setBusy(false);
    }
  }

  function save(event) {
    event.preventDefault();
    const form = new FormData(event.target);
    const body = { score: Number(form.get("score")), feedback: form.get("feedback") };
    if (evaluation) send(`/evaluations/${evaluation.id}`, { method: "PUT", body });
    else send(`/submissions/${submissionId}/evaluations`, { method: "POST", body });
  }

  function remove() {
    if (window.confirm("Delete your evaluation? The audit log keeps a record of it.")) {
      send(`/evaluations/${evaluation.id}`, { method: "DELETE" });
    }
  }

  return (
    <form className="card" onSubmit={save}>
      <h2>{evaluation ? "Your evaluation" : "Evaluate this output"}</h2>
      <label>
        Score (1–10)
        <input name="score" type="number" min="1" max="10" step="1" required
          defaultValue={evaluation?.score} />
      </label>
      <label>
        Feedback (max 300 characters)
        <textarea name="feedback" rows="3" maxLength="300" required
          defaultValue={evaluation?.feedback} />
      </label>
      <Message {...message} />
      <div className="actions">
        <button disabled={busy}>{evaluation ? "Save changes" : "Save evaluation"}</button>
        {evaluation && (
          <button type="button" className="danger" disabled={busy} onClick={remove}>Delete</button>
        )}
      </div>
    </form>
  );
}

export default function SubmissionPage({ user }) {
  const { id } = useParams();
  const { data: submission, error, reload } = useApi(`/submissions/${id}`);

  if (!submission) return error ? <Message error={error} /> : <p>Loading…</p>;

  const mine = submission.evaluations.find((e) => e.evaluator.id === user.id);
  return (
    <>
      <p><Link to="/">← All outputs</Link></p>
      <h1>Submission #{submission.id}</h1>
      <section className="card">
        <dl>
          <dt>Agent</dt><dd>{submission.agent_name ?? "–"}</dd>
          <dt>Use case</dt><dd>{submission.use_case ?? "–"}</dd>
          <dt>Generated</dt><dd>{submission.generated_on ?? "–"}</dd>
          <dt>Submitted</dt>
          <dd>{formatTime(submission.created_at)} by {submission.submitter.username}</dd>
        </dl>
        <h2>Raw output</h2>
        <pre>{submission.output}</pre>
      </section>

      {user.role === "evaluator" && (
        // The key gives a fresh form when an evaluation is created or deleted.
        <EvaluationForm key={mine?.id ?? "new"} submissionId={submission.id}
          evaluation={mine} onSaved={reload} />
      )}

      <section className="card">
        <h2>Evaluations ({submission.evaluations.length})</h2>
        {submission.evaluations.length === 0 && <p>None yet.</p>}
        <ul>
          {submission.evaluations.map((e) => (
            <li key={e.id}><strong>{e.score}/10</strong> {e.evaluator.username}: {e.feedback}</li>
          ))}
        </ul>
      </section>
    </>
  );
}
