import { useState } from "react";

import { requestJson } from "../api.js";
import { Message } from "../components.jsx";

export default function LoginPage({ onLogin }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(event.target));
    setBusy(true);
    try {
      onLogin(await requestJson("/auth/login", { method: "POST", body }));
    } catch (failure) {
      setError(failure.message);
      setBusy(false);
    }
  }

  return (
    <main className="login">
      <h1>Agent Output Audit</h1>
      <form className="card" onSubmit={submit}>
        <label>
          Email
          <input name="email" type="email" autoComplete="username" required />
        </label>
        <label>
          Password
          <input name="password" type="password" autoComplete="current-password" required />
        </label>
        <Message error={error} />
        <button disabled={busy}>Log in</button>
      </form>
    </main>
  );
}
