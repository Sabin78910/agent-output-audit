// Talks to the backend and keeps the login for this browser tab.
import { useCallback, useEffect, useState } from "react";

const SESSION_KEY = "session";

export function loadSession() {
  return JSON.parse(sessionStorage.getItem(SESSION_KEY));
}

export function saveSession(session) {
  if (session) sessionStorage.setItem(SESSION_KEY, JSON.stringify(session));
  else sessionStorage.removeItem(SESSION_KEY);
}

// FastAPI sends `detail` as text for our own errors and as a list for field errors.
function errorText(detail) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((e) => `${e.loc.at(-1)}: ${e.msg}`).join("\n");
  return "The server could not complete the request. Is the backend running?";
}

export async function request(path, { method = "GET", body } = {}) {
  const session = loadSession();
  const headers = {};
  if (session) headers.Authorization = `Bearer ${session.access_token}`;
  const isForm = body instanceof FormData;
  if (body && !isForm) headers["Content-Type"] = "application/json";

  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: body && !isForm ? JSON.stringify(body) : body,
  });
  if (response.ok) return response;

  if (response.status === 401 && session) {
    window.dispatchEvent(new Event("session-expired"));
  }
  const data = await response.json().catch(() => ({}));
  throw new Error(errorText(data.detail));
}

export async function requestJson(path, options) {
  return (await request(path, options)).json();
}

// Build a query string without the empty filters.
export function toQuery(params) {
  return new URLSearchParams(Object.entries(params).filter(([, value]) => value !== ""));
}

// Load data for a page, and load it again when the path changes or reload() is called.
export function useApi(path) {
  const [state, setState] = useState({ data: null, error: "" });
  const [version, setVersion] = useState(0);

  useEffect(() => {
    // An older, slower answer must not replace the newest one.
    let current = true;
    requestJson(path)
      .then((data) => current && setState({ data, error: "" }))
      .catch((error) => current && setState({ data: null, error: error.message }));
    return () => {
      current = false;
    };
  }, [path, version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);
  return { ...state, reload };
}
