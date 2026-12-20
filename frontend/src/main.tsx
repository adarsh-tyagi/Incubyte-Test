import * as React from "react";
import { useState, useEffect, FormEvent } from "react";
import { createRoot } from "react-dom/client";
import { api, clear, Report, useData } from "./api";
import { Dashboard } from "./Dashboard";
import { Directory } from "./Directory";
import "./style.css";

function Logo() {
  return (
    <div className="logo">
      <i>
        <b />
        <b />
        <b />
      </i>
      PayScope
    </div>
  );
}
function Login({
  enter,
  notice,
}: {
  enter: (email: string) => void;
  notice: string;
}) {
  const [error, setError] = useState(notice),
    [busy, setBusy] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api(
        "auth/login",
        "POST",
        Object.fromEntries(new FormData(e.currentTarget))
      );
      const me = await api<{ email: string }>("auth/me");
      enter(me.email);
    } catch (err) {
      clear();
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="login">
      <section>
        <Logo />
        <div>
          <small>ACME / PEOPLE OPERATIONS</small>
          <h1>
            Compensation
            <br />
            in focus.
          </h1>
          <p>Explore pay across teams, countries and roles.</p>
        </div>
        <svg
          aria-hidden="true"
          viewBox="0 0 650 310"
          preserveAspectRatio="none"
        >
          {Array.from({ length: 32 }, (_, i) => (
            <path
              key={i}
              d={`M-10 ${110 + i * 6} C200 ${-120 + i * 11} 320 ${
                390 - i * 8
              } 670 ${8 + i * 10}`}
              stroke="currentColor"
              strokeWidth="1.5"
              fill="none"
            />
          ))}
        </svg>
      </section>
      <form onSubmit={submit}>
        <small>HR WORKSPACE</small>
        <h2>Welcome back</h2>
        <p>Sign in with your ACME HR account.</p>
        <label>
          Work email
          <input
            name="email"
            type="email"
            autoComplete="username"
            required
            placeholder="you@company.com"
          />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            autoComplete="current-password"
            required
          />
        </label>
        {error && <p role="alert">{error}</p>}
        <button disabled={busy}>{busy ? "Signing in…" : "Sign in →"}</button>
      </form>
    </main>
  );
}
function Workspace({ email, exit }: { email: string; exit: () => void }) {
  const [directory, show] = useState(false),
    [rev, refresh] = useState(0);
  const { data, error } = useData<Report>("analytics/dashboard", rev);
  const update = () => refresh((x) => x + 1);
  return (
    <>
      <header>
        <Logo />
        <nav>
          {["Overview", "Employees"].map((item, i) => (
            <button
              key={item}
              aria-pressed={directory === !!i}
              onClick={() => show(!!i)}
            >
              {item}
            </button>
          ))}
        </nav>
        <span className="user">{email}</span>
        <button className="quiet" onClick={exit}>
          Sign out
        </button>
      </header>
      <main className="workspace">
        {error && (
          <p role="alert">
            {error} <button onClick={update}>Retry</button>
          </p>
        )}
        {directory ? (
          <Directory options={data} refresh={update} rev={rev} />
        ) : data ? (
          <Dashboard all={data} open={() => show(true)} />
        ) : (
          !error && <p role="status">Loading overview…</p>
        )}
      </main>
    </>
  );
}
function App() {
  const [email, setEmail] = useState(""),
    [notice, setNotice] = useState("");
  useEffect(() => {
    function expired() {
      clear();
      setNotice("Session expired. Sign in again.");
      setEmail("");
    }
    window.addEventListener("expired", expired);
    return () => window.removeEventListener("expired", expired);
  }, []);
  async function exit() {
    let message = "";
    try {
      await api("auth/logout", "POST");
    } catch {
      message = "Signed out locally. Server logout could not be confirmed.";
    } finally {
      clear();
      setNotice(message);
      setEmail("");
    }
  }
  return email ? (
    <Workspace email={email} exit={exit} />
  ) : (
    <Login enter={setEmail} notice={notice} />
  );
}
createRoot(document.getElementById("root")!).render(<App />);
