// Root component: keeps the login and decides which page each role can open.
import { useEffect, useState } from "react";
import { BrowserRouter, Navigate, NavLink, Route, Routes } from "react-router-dom";

import { loadSession, saveSession } from "./api.js";
import AuditPage from "./pages/AuditPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import SubmissionPage from "./pages/SubmissionPage.jsx";

export default function App() {
  const [session, setSession] = useState(loadSession);

  function changeSession(next) {
    saveSession(next);
    setSession(next);
  }

  useEffect(() => {
    const logOut = () => changeSession(null);
    window.addEventListener("session-expired", logOut);
    return () => window.removeEventListener("session-expired", logOut);
  }, []);

  if (!session) return <LoginPage onLogin={changeSession} />;

  const { user } = session;
  // Hiding pages is only for convenience. The backend checks the role on every request.
  const isAdmin = user.role === "admin";
  return (
    <BrowserRouter>
      <header>
        <strong>Agent Output Audit</strong>
        <nav aria-label="Main">
          <NavLink to="/" end>Outputs</NavLink>
          {isAdmin && <NavLink to="/audit">Audit log</NavLink>}
        </nav>
        <span className="user">{user.username} ({user.role})</span>
        <button type="button" className="secondary" onClick={() => changeSession(null)}>
          Log out
        </button>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<DashboardPage user={user} />} />
          <Route path="/submissions/:id" element={<SubmissionPage user={user} />} />
          {isAdmin && <Route path="/audit" element={<AuditPage />} />}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </BrowserRouter>
  );
}
