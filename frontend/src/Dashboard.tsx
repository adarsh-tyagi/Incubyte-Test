import * as React from "react";
import { useState } from "react";
import {
  Report,
  Fields,
  count,
  money,
  label,
  dimensions,
  query,
  useData,
} from "./api";

export function Filters({
  all,
  fields,
  change,
}: {
  all?: Report;
  fields: Fields;
  change: (key: string, value: string) => void;
}) {
  return (
    <>
      {dimensions.map((key) => (
        <select
          key={key}
          aria-label={label(key)}
          value={fields[key] || ""}
          onChange={(e) => change(key, e.target.value)}
        >
          <option value="">
            All{" "}
            {key === "country" ? "countries" : label(key).toLowerCase() + "s"}
          </option>
          {all?.[("by_" + key) as "by_country"].map((g) => (
            <option key={g.name}>{g.name}</option>
          ))}
        </select>
      ))}
    </>
  );
}
export function Dashboard({ all, open }: { all: Report; open: () => void }) {
  const [fields, set] = useState<Fields>({});
  const params = query(fields);
  return (
    <>
      <div className="title">
        <div>
          <small>ACME / COMPENSATION</small>
          <h1>Salary overview</h1>
          <p>
            Active employees · Annual base pay in USD · Rates as of{" "}
            {all.rate_date}
          </p>
        </div>
        <button onClick={open}>View employees →</button>
      </div>
      <div className="filters">
        <Filters
          all={all}
          fields={fields}
          change={(k, v) => set({ ...fields, [k]: v })}
        />
        <button className="quiet" onClick={() => set({})}>
          Reset
        </button>
      </div>
      {params ? <Filtered params={params} /> : <Charts report={all} />}
    </>
  );
}
function Filtered({ params }: { params: string }) {
  const { data, error } = useData<Report>("analytics/dashboard?" + params);
  return data ? (
    <Charts report={data} />
  ) : (
    <p role={error ? "alert" : "status"}>{error || "Updating…"}</p>
  );
}
function Charts({ report: r }: { report: Report }) {
  const [group, set] = useState<
    "by_country" | "by_department" | "by_level" | "by_job_title"
  >("by_department");
  const s = r.summary,
    rows = [...r[group]].sort((a, b) => Number(b.mean) - Number(a.mean));
  const max = Math.max(1, ...r.bands.map((b) => b.headcount));
  if (!s.headcount)
    return (
      <article>
        No active employees match these filters. Try removing a filter.
      </article>
    );
  return (
    <>
      <div className="cards">
        {[
          ["Annual payroll", money(s.payroll), "USD · Active employees"],
          ["Headcount", count(s.headcount), s.country_count + " countries"],
          ["Average salary", money(s.mean), "Min " + money(s.minimum)],
          ["Median salary", money(s.median), "Max " + money(s.maximum)],
        ].map(([name, value, sub]) => (
          <article key={name}>
            <span>{name}</span>
            <strong>{value}</strong>
            <span>{sub}</span>
          </article>
        ))}
      </div>
      <div className="charts">
        <article>
          <h2>Salary distribution</h2>
          <p>Employees by annual pay band</p>
          <div className="bars">
            {r.bands.map((b) => (
              <div key={b.lower}>
                <b>{count(b.headcount)}</b>
                <i style={{ height: (145 * b.headcount) / max }} />
                <span>
                  {b.lower / 1000}
                  {b.upper ? "–" + b.upper / 1000 + "k" : "k+"}
                </span>
              </div>
            ))}
          </div>
        </article>
        <article>
          <div className="row">
            <h2>Average salary</h2>
            <select
              aria-label="Group by"
              value={group}
              onChange={(e) => set(e.target.value as typeof group)}
            >
              {dimensions.map((k) => (
                <option key={k} value={"by_" + k}>
                  {label(k)}
                </option>
              ))}
            </select>
          </div>
          {rows.map((g) => (
            <div className="meter" key={g.name}>
              <span>{g.name}</span>
              <div>
                <i
                  style={{
                    width:
                      (100 * Number(g.mean)) / Number(rows[0].mean || 1) + "%",
                  }}
                />
              </div>
              <b>{money(g.mean)}</b>
            </div>
          ))}
        </article>
      </div>
      <article>
        <h2>Pay by {label(group.slice(3)).toLowerCase()}</h2>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {["Group", "Employees", "Payroll", "Mean", "Median"].map(
                  (x) => (
                    <th key={x}>{x}</th>
                  )
                )}
              </tr>
            </thead>
            <tbody>
              {rows.map((g) => (
                <tr key={g.name}>
                  <td>{g.name}</td>
                  <td>{count(g.headcount)}</td>
                  <td>{money(g.payroll, "USD", 2)}</td>
                  <td>{money(g.mean, "USD", 2)}</td>
                  <td>{money(g.median, "USD", 2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
    </>
  );
}
