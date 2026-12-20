import * as React from "react";
import { useState, useEffect, useRef, FormEvent } from "react";
import {
  api,
  count,
  dimensions,
  Employee,
  Entry,
  Fields,
  label,
  money,
  query,
  Report,
  useData,
} from "./api";
import { Filters } from "./Dashboard";

type Page = {
  items: Employee[];
  total: number;
  page: number;
  page_size: number;
};
export function Directory({
  options,
  refresh,
  rev,
}: {
  options?: Report;
  refresh: () => void;
  rev: number;
}) {
  const [fields, set] = useState<Fields>({}),
    [search, find] = useState(""),
    [id, select] = useState<number | null>(null);
  const [message, notify] = useState(""),
    [exporting, download] = useState(false);
  function change(key: string, value: string) {
    set((f) => ({ ...f, [key]: value, page: "1" }));
  }
  useEffect(() => {
    const timer = setTimeout(() => change("search", search.trim()), 300);
    return () => clearTimeout(timer);
  }, [search]);
  const params = query({ ...fields, page_size: "12" });
  const { data, error } = useData<Page>("employees?" + params, rev);
  const pages = data ? Math.ceil(data.total / data.page_size) : 0;
  async function csv() {
    download(true);
    notify("");
    try {
      const file = await api<Blob>("employees/export?" + params);
      const link = document.createElement("a");
      link.href = URL.createObjectURL(file);
      link.download = "employees.csv";
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    } catch (e) {
      notify((e as Error).message);
    } finally {
      download(false);
    }
  }
  return (
    <>
      <div className="title">
        <div>
          <small>ACME / PEOPLE</small>
          <h1>Employees</h1>
          <p>Manage profiles and annual base pay.</p>
        </div>
        <div className="row">
          <button
            className="outline"
            disabled={exporting || !data?.total}
            onClick={csv}
          >
            {exporting ? "Exporting…" : "↓ Export CSV"}
          </button>
          <button onClick={() => select(0)}>+ Add employee</button>
        </div>
      </div>
      <div className="filters">
        <input
          type="search"
          aria-label="Search employees"
          placeholder="Name, email or code"
          value={search}
          onChange={(e) => find(e.target.value)}
        />
        <Filters all={options} fields={fields} change={change} />
        <select
          aria-label="Status"
          value={fields.is_active || ""}
          onChange={(e) => change("is_active", e.target.value)}
        >
          <option value="">All statuses</option>
          <option value="true">Active</option>
          <option value="false">Inactive</option>
        </select>
        {["min", "max"].map((k) => (
          <input
            key={k}
            type="number"
            step="any"
            min="0"
            placeholder={label(k) + " USD"}
            aria-label={label(k) + " USD"}
            value={fields[k + "_salary_usd"] || ""}
            onChange={(e) => change(k + "_salary_usd", e.target.value)}
          />
        ))}
        <button
          className="quiet"
          onClick={() => {
            set({});
            find("");
          }}
        >
          Reset
        </button>
      </div>
      {message && <p role="alert">{message}</p>}
      <article>
        {error ? (
          <p role="alert">
            {error} <button onClick={refresh}>Retry</button>
          </p>
        ) : !data ? (
          <p role="status">Loading employees…</p>
        ) : (
          <>
            <div className="row">
              <h2>{count(data.total)} matches</h2>
              <span>Annual salary · Sort by USD</span>
            </div>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    {Object.entries({
                      name: "Employee",
                      code: "Code",
                      department: "Team / Role",
                      country: "Country",
                      salary_usd: "Annual salary",
                      is_active: "Status",
                    }).map(([key, text]) => (
                      <th key={key}>
                        <button
                          className="sort"
                          onClick={() =>
                            set({
                              ...fields,
                              page: "1",
                              sort_by: key,
                              direction:
                                (fields.sort_by || "name") === key &&
                                fields.direction !== "desc"
                                  ? "desc"
                                  : "asc",
                            })
                          }
                        >
                          {text}{" "}
                          {(fields.sort_by || "name") === key
                            ? fields.direction === "desc"
                              ? "↓"
                              : "↑"
                            : "↕"}
                        </button>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((emp) => (
                    <tr key={emp.id} onClick={() => select(emp.id)}>
                      <td>
                        <button className="sort">{emp.name}</button>
                        <span>{emp.email}</span>
                      </td>
                      <td>{emp.code}</td>
                      <td>
                        {emp.department}
                        <span>
                          {emp.level} · {emp.job_title}
                        </span>
                      </td>
                      <td>{emp.country}</td>
                      <td>
                        {money(emp.annual_salary, emp.currency, 2)}{" "}
                        {emp.currency}
                        <span>{money(emp.salary_usd)} USD</span>
                      </td>
                      <td>
                        <em className={emp.is_active ? "active" : ""}>
                          {emp.is_active ? "Active" : "Inactive"}
                        </em>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!data.items.length && (
              <p>No employees on this page. Reset filters or go back.</p>
            )}
            <div className="row pager">
              <button
                className="outline"
                disabled={data.page <= 1}
                onClick={() => set({ ...fields, page: String(data.page - 1) })}
              >
                Previous
              </button>
              <span>
                Page {data.page} of {Math.max(1, pages)}
              </span>
              <button
                className="outline"
                disabled={data.page >= pages}
                onClick={() => set({ ...fields, page: String(data.page + 1) })}
              >
                Next
              </button>
            </div>
          </>
        )}
      </article>
      {id !== null && (
        <Panel
          id={id}
          close={() => select(null)}
          saved={(next) => {
            refresh();
            select(next);
          }}
          rev={rev}
        />
      )}
    </>
  );
}

type PanelProps = {
  id: number;
  close: () => void;
  saved: (id: number) => void;
  rev: number;
};
function Panel(props: PanelProps) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog aria-label="Employee details" ref={ref} onCancel={props.close}>
      <button aria-label="Close" className="close quiet" onClick={props.close}>
        ×
      </button>
      {props.id ? (
        <Profile {...props} key={props.rev} />
      ) : (
        <Editor {...props} mode="new" />
      )}
    </dialog>
  );
}
function Profile(props: PanelProps) {
  const [mode, set] = useState<"view" | "edit" | "revise" | "status">("view");
  const path = "employees/" + props.id;
  const emp = useData<Employee>(path),
    history = useData<Entry[]>(path + "/salaries");
  const e = emp.data;
  if (emp.error || history.error)
    return <p role="alert">{emp.error || history.error}</p>;
  if (!e || !history.data) return <p>Loading profile…</p>;
  if (mode !== "view")
    return (
      <Editor
        {...props}
        mode={mode}
        employee={e}
        cancel={() => set("view")}
        latest={history.data[0].effective_date}
      />
    );
  return (
    <>
      <small>
        {e.code} · {e.is_active ? "Active" : "Inactive"}
      </small>
      <h2>{e.name}</h2>
      <p>{e.email}</p>
      <p>
        {e.level} · {e.job_title} · {e.department}
        <br />
        {e.country} · Joined {e.joining_date}
      </p>
      <div className="pay">
        <span>Annual salary · {e.currency}</span>
        <strong>{money(e.annual_salary, e.currency, 2)}</strong>
        <span>
          {money(e.salary_usd, "USD", 2)} USD · Rates {e.rate_date}
        </span>
      </div>
      <div className="actions">
        {e.is_active &&
          (history.data[0].effective_date >=
          new Date().toISOString().slice(0, 10) ? (
            <span>
              Today's salary is recorded. You can revise it tomorrow (UTC).
            </span>
          ) : (
            <button onClick={() => set("revise")}>Revise salary</button>
          ))}
        <button className="outline" onClick={() => set("edit")}>
          Edit profile
        </button>
        <button className="quiet" onClick={() => set("status")}>
          {e.is_active ? "Deactivate" : "Reactivate"}
        </button>
      </div>
      <h3>Salary history</h3>
      {history.data.map((row) => (
        <section className="history" key={row.id}>
          <div className="row">
            <b>{money(row.annual_salary, row.currency, 2)}</b>
            <span>
              {row.increment_percent === null
                ? "Initial"
                : (Number(row.increment_percent) > 0 ? "+" : "") +
                  row.increment_percent +
                  "%"}
            </span>
          </div>
          <p>{row.reason}</p>
          <span>
            {row.effective_date} · HR #{row.changed_by}
          </span>
        </section>
      ))}
    </>
  );
}

function Editor({
  employee: e,
  mode,
  latest,
  saved,
  cancel,
  close,
  id,
}: PanelProps & {
  employee?: Employee;
  mode: "new" | "edit" | "revise" | "status";
  cancel?: () => void;
  latest?: string;
}) {
  const [busy, setBusy] = useState(false),
    [error, show] = useState("");
  const title = {
    new: "Add employee",
    edit: "Edit profile",
    status: e?.is_active ? "Deactivate" : "Reactivate",
    revise: "Revise salary",
  }[mode];
  async function submit(ev: FormEvent<HTMLFormElement>) {
    ev.preventDefault();
    setBusy(true);
    show("");
    const values = Object.fromEntries(new FormData(ev.currentTarget));
    try {
      const path = "employees" + (id ? "/" + id : "");
      if (mode === "status")
        await api(path + "/status", "PATCH", { is_active: !e!.is_active });
      else if (mode === "revise")
        await api(path + "/salaries", "POST", {
          ...values,
          expected_salary_id: e!.current_salary_id,
        });
      else {
        const result = await api<Employee>(path, id ? "PATCH" : "POST", values);
        saved(result.id);
        return;
      }
      saved(id);
    } catch (err) {
      show((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const today = new Date().toISOString().slice(0, 10);
  return (
    <form onSubmit={submit}>
      <small>{e?.name || "EMPLOYEE RECORD"}</small>
      <h2>{title}</h2>
      {mode === "status" && (
        <p>{title} this employee? Salary history will be preserved.</p>
      )}
      {(mode === "edit" || mode === "new") && (
        <div className="grid">
          {(["name", "email", ...dimensions] as const).map((k) => (
            <label key={k}>
              {label(k)}
              <input
                required
                maxLength={k === "email" ? 254 : 120}
                name={k}
                type={k === "email" ? "email" : "text"}
                defaultValue={e?.[k]}
              />
            </label>
          ))}
          {!id && (
            <>
              <label>
                Employee code
                <input
                  name="code"
                  required
                  pattern="[a-zA-Z0-9_\-]+"
                  maxLength={32}
                />
              </label>
              <label>
                Joining date
                <input required type="date" max={today} name="joining_date" />
              </label>
              <label>
                Currency
                <select name="currency">
                  {["USD", "INR", "GBP", "CAD", "EUR", "AUD", "SGD", "JPY"].map(
                    (c) => (
                      <option key={c}>{c}</option>
                    )
                  )}
                </select>
              </label>
            </>
          )}
        </div>
      )}
      {mode === "revise" && (
        <p>
          Current pay {money(e!.annual_salary, e!.currency, 2)} · Effective{" "}
          {latest}
        </p>
      )}
      {(mode === "new" || mode === "revise") && (
        <label>
          Annual salary {e?.currency}
          <input
            required
            name="annual_salary"
            type="number"
            step="0.01"
            min="0.01"
          />
        </label>
      )}
      {mode === "revise" && (
        <>
          <label>
            Effective date
            <input
              required
              name="effective_date"
              type="date"
              max={today}
              min={new Date(Date.parse(latest!) + 86400000)
                .toISOString()
                .slice(0, 10)}
            />
          </label>
          <label>
            Reason
            <input required name="reason" maxLength={500} />
          </label>
        </>
      )}
      {error && (
        <p role="alert">
          {error}{" "}
          {id > 0 && (
            <button type="button" onClick={() => saved(id)}>
              Reload profile
            </button>
          )}
        </p>
      )}
      <div className="actions">
        <button disabled={busy}>
          {busy ? "Saving…" : mode === "edit" ? "Save changes" : title}
        </button>
        <button type="button" className="quiet" onClick={cancel || close}>
          Cancel
        </button>
      </div>
    </form>
  );
}
