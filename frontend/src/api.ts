import { useEffect, useState } from "react";
export type Fields = Record<string, string>;
export type Employee = {
  id: number;
  current_salary_id: number;
  name: string;
  email: string;
  code: string;
  country: string;
  level: string;
  department: string;
  job_title: string;
  is_active: boolean;
  joining_date: string;
  annual_salary: string;
  currency: string;
  salary_usd: string;
  rate_date: string;
};
export type Entry = {
  id: number;
  annual_salary: string;
  currency: string;
  effective_date: string;
  reason: string;
  changed_by: number;
  increment_percent: string | null;
};
export type Group = {
  name: string;
  mean: string;
  median: string;
  payroll: string;
  headcount: number;
};
export type Report = {
  summary: Group & { country_count: number; minimum: string; maximum: string };
  rate_date: string;
  bands: { lower: number; upper: number | null; headcount: number }[];
  by_country: Group[];
  by_department: Group[];
  by_job_title: Group[];
  by_level: Group[];
};
export const dimensions = [
  "country",
  "department",
  "job_title",
  "level",
] as const;
export const label = (key: string) =>
  key.replaceAll("_", " ").replace(/^./, (s) => s.toUpperCase());
export const money = (v: string | null, currency = "USD", digits = 0) =>
  v == null
    ? "—"
    : Number(v).toLocaleString("en-US", {
        style: "currency",
        currency,
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      });
export const count = (n: number) => n.toLocaleString("en-US");
export const query = (fields: Fields) =>
  new URLSearchParams(
    Object.entries(fields).filter(([, v]) => v.trim())
  ).toString();
let token = "";
export function clear() {
  token = "";
}
export async function api<T>(
  path: string,
  method = "GET",
  body?: object,
  signal?: AbortSignal
): Promise<T> {
  const res = await fetch("/api/v1/" + path, {
    method,
    signal,
    cache: "no-store",
    headers: {
      ...(token ? { Authorization: "Bearer " + token } : {}),
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    if (res.status === 401 && path !== "auth/login")
      window.dispatchEvent(new Event("expired"));
    const { detail } = await res.json().catch(() => ({}));
    throw new Error(
      Array.isArray(detail)
        ? detail.map((e) => e.loc.slice(1).join(" ") + " " + e.msg).join(" · ")
        : detail || "Request failed. Please try again."
    );
  }
  if (res.status === 204) return undefined as T;
  if (res.headers.get("content-type")?.includes("text/csv"))
    return (await res.blob()) as T;
  const data = await res.json();
  if (path === "auth/login") token = data.access_token;
  return data;
}
export function useData<T>(path: string, revision = 0) {
  const key = path + "#" + revision;
  const [state, set] = useState<{ key: string; data?: T; error?: string }>({
    key: "",
  });
  useEffect(() => {
    const controller = new AbortController();
    api<T>(path, "GET", undefined, controller.signal)
      .then((data) => set({ key, data }))
      .catch((e) => {
        if (!controller.signal.aborted) set({ key, error: e.message });
      });
    return () => controller.abort();
  }, [key, path]);
  return state.key === key ? state : { data: undefined, error: undefined };
}
