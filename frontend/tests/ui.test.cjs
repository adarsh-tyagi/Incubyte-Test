const { test } = require("node:test");
const assert = require("node:assert/strict");
const { JSDOM } = require("jsdom");
const fs = require("node:fs");
const html = fs.readFileSync("index.html", "utf8");
const bundle = require("esbuild")
  .buildSync({
    entryPoints: ["src/main.tsx"],
    bundle: true,
    write: false,
    outdir: "dist",
    define: { "process.env.NODE_ENV": '"production"' },
  })
  .outputFiles.find((f) => f.path.endsWith(".js")).text;
const employee = {
  id: 1,
  name: "Pat Lee",
  code: "A1",
  annual_salary: "12000",
  currency: "USD",
  is_active: true,
  salary_usd: "12000",
  current_salary_id: 9,
};
const group = {
  name: "India",
  headcount: 1,
  payroll: "12000",
  mean: "12000",
  median: "12000",
};
const report = {
  summary: { ...group, country_count: 1 },
  bands: [{ lower: 0, upper: 25000, headcount: 1 }],
  by_country: [group],
  by_department: [group],
  by_level: [group],
  by_job_title: [group],
};
async function setup(t, handler) {
  const dom = new JSDOM(html, {
    runScripts: "outside-only",
    url: "http://test/",
  });
  t.after(() => dom.window.close());
  const w = dom.window,
    d = w.document;
  w.HTMLElement.prototype.showModal = function () {
    this.open = true;
  };
  const calls = [];
  w.fetch = async (path, options) => {
    calls.push({ path, options });
    const data =
      handler?.(path, options) ??
      (path.endsWith("login")
        ? { access_token: "abc" }
        : path.endsWith("/me")
        ? { email: "hr@example.org" }
        : path.includes("dashboard")
        ? report
        : path.includes("salaries")
        ? [
            {
              ...employee,
              effective_date: "2024-01-01",
              increment_percent: null,
            },
          ]
        : path.endsWith("/1")
        ? employee
        : { items: [employee], total: 1, page: 1, page_size: 12 });
    return new Response(JSON.stringify(data), { status: data.status || 200 });
  };
  w.eval(bundle);
  async function wait(fn) {
    for (let i = 0; i < 100; i++) {
      if (fn()) return;
      await new Promise((resolve) => setTimeout(resolve, 10));
    }
    throw Error(d.body.textContent);
  }
  function click(title) {
    const btn = [...d.querySelectorAll("button")].find(
      (b) => b.textContent.trim() === title
    );
    assert.ok(btn, title);
    btn.click();
  }
  await wait(() => d.querySelector("form"));
  d.querySelector("[name=email]").value = "hr@example.org";
  d.querySelector("[name=password]").value = "test";
  click("Sign in →");
  return { d, w, wait, click, calls };
}
test("failed login stays on the sign-in screen", async (t) => {
  const { wait, d } = await setup(t, () => ({
    status: 401,
    detail: "Invalid credentials",
  }));
  await wait(() => d.body.textContent.includes("Invalid credentials"));
  assert.equal(d.querySelector("nav"), null);
});
test("dashboard uses authorized requests and country filter", async (t) => {
  const { d, w, wait, calls, click } = await setup(t);
  await wait(() => d.querySelector(".cards"));
  assert.ok(d.body.textContent.includes("$12,000"));
  const select = d.querySelector("[aria-label=Country]");
  select.value = "India";
  select.dispatchEvent(new w.Event("change", { bubbles: true }));
  await wait(() => calls.some((c) => c.path.endsWith("?country=India")));
  assert.equal(calls.at(-1).options.headers.Authorization, "Bearer abc");
  click("Sign out");
  await wait(() => d.querySelector("input[name=password]"));
});
test("salary revision includes original ID and offers reload on conflict", async (t) => {
  const { d, wait, calls, click } = await setup(t, (p, o) =>
    p.endsWith("salaries") && o.method === "POST"
      ? { status: 409, detail: "Salary changed" }
      : null
  );
  await wait(() => d.querySelector("nav"));
  click("Employees");
  await wait(() => d.querySelector("td button"));
  click("Pat Lee");
  await wait(() => d.querySelector(".history"));
  click("Revise salary");
  await wait(() => d.querySelector("[name=reason]"));
  for (const [key, value] of Object.entries({
    annual_salary: "14000",
    effective_date: "2025-01-01",
    reason: "Annual review",
  }))
    d.querySelector("[name=" + key + "]").value = value;
  click("Revise salary");
  await wait(() => d.body.textContent.includes("Reload profile"));
  assert.equal(JSON.parse(calls.at(-1).options.body).expected_salary_id, 9);
  click("Reload profile");
  await wait(() => d.querySelector(".history"));
});
test("deactivation requires confirmation and sends only status", async (t) => {
  const { d, wait, calls, click } = await setup(t);
  await wait(() => d.querySelector("nav"));
  click("Employees");
  await wait(() => d.querySelector("td button"));
  click("Pat Lee");
  await wait(() => d.querySelector(".history"));
  click("Deactivate");
  await wait(() => d.querySelector("dialog form"));
  assert.equal(
    calls.some((c) => c.options.method === "PATCH"),
    false
  );
  click("Deactivate");
  await wait(() => calls.some((c) => c.options.method === "PATCH"));
  const change = calls.find((c) => c.options.method === "PATCH");
  assert.equal(change.path, "/api/v1/employees/1/status");
  assert.deepEqual(JSON.parse(change.options.body), { is_active: false });
  await wait(() => d.querySelector(".history"));
});
test("new employee form posts initial salary together with profile", async (t) => {
  const { d, wait, calls, click } = await setup(t, (p, o) =>
    p === "/api/v1/employees" && o.method === "POST" ? employee : null
  );
  await wait(() => d.querySelector("nav"));
  click("Employees");
  await wait(() => d.querySelector("td button"));
  click("+ Add employee");
  await wait(() => d.querySelector("dialog form"));
  for (const [key, value] of Object.entries({
    name: "Pat Lee",
    code: "NEW1",
    email: "pat@example.org",
    country: "India",
    level: "Senior",
    department: "Engineering",
    job_title: "Engineer",
    joining_date: "2024-01-01",
    annual_salary: "12000",
  }))
    d.querySelector("[name=" + key + "]").value = value;
  click("Add employee");
  await wait(() => d.querySelector(".history"));
  const request = calls.find(
    (c) => c.options.method === "POST" && c.path === "/api/v1/employees"
  );
  assert.equal(JSON.parse(request.options.body).annual_salary, "12000");
});
