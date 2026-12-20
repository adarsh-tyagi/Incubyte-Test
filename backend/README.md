# PayScope backend

Use Windows CMD, Python 3.11+, uv and Docker Desktop. From the project root, run the following once for a fresh checkout. Skip this step if .env already exists.

```cmd
if not exist .env copy .env.example .env
notepad .env
```

Set POSTGRES_PASSWORD to a unique random value before first startup. Keep .env private. Compose and Pydantic Settings read the same root file. Shell variables override the file, so clear any old local password with the first command below. Changing the file does not rotate credentials in an existing PostgreSQL volume.

```cmd
set "POSTGRES_PASSWORD="
docker compose up -d --wait db
cd backend
uv sync --locked
uv run alembic upgrade head
uv run alembic check
uv run python -m scripts.seed
uv run python -m scripts.init_secret
uv run python -m scripts.create_hr
uv run pytest -q
uv run uvicorn app.main:app --reload
```

GET /health at http://127.0.0.1:8000 checks process liveness. The seed creates 10,000 synthetic employees (9,500 active), 15,000 salary entries, eight rates and a non-login audit user. Nonempty databases are skipped.

To test migrations against local Compose from backend, use a temporary CMD setting. The integration test creates a separate schema and rolls back its transaction.

```cmd
set "RUN_LOCAL_POSTGRES_TESTS=true"
uv run pytest -q
set "RUN_LOCAL_POSTGRES_TESTS="
```

DATABASE_URL overrides the application connection. TEST_DATABASE_URL overrides the local test connection. Use postgresql+psycopg URLs only for explicit external connections. Keep deployment credentials in the hosting environment.

## HR sign-in

Seed before creating the first HR account. The setup script generates a local JWT_SECRET once. The account script prompts for an email and a password of at least 15 characters. Run it once per account. The seed actor cannot sign in.

Open http://127.0.0.1:8000/docs and use POST /api/v1/auth/login with the email and password. Paste the returned access_token into Authorize. GET /api/v1/auth/me returns the account ID and email. POST /api/v1/auth/logout revokes that session. Reusing its token should return HTTP 401. Sessions expire after 30 minutes.

## Employee directory

Authorize in Swagger before calling /api/v1/employees. POST creates the profile and salary in a single transaction. For example, after loading the demo rates, use this JSON with a unique code and email.

```json
{
  "code": "AC42", "name": "Sam Lee", "email": "sam@example.org",
  "country": "India", "department": "Engineering", "job_title": "Developer",
  "level": "Senior", "joining_date": "2024-01-01",
  "annual_salary": "1000000.00", "currency": "INR"
}
```

GET /api/v1/employees?country=India&is_active=true&sort_by=salary_usd&direction=desc&page=1&page_size=25 lists active employees in India by descending annual pay. Omit is_active to see both statuses. Use search for partial name, code or email matches. Salary range bounds min_salary_usd and max_salary_usd are inclusive. Each result includes the original amount, converted amount and rate date.

Use the numeric id from the response for GET or PATCH /api/v1/employees/{id}. Profile edits support name, email, country, department, job_title and level. PATCH /api/v1/employees/{id}/status with {"is_active":false} deactivates the record while preserving salary history. Send true to reactivate.

## Salary revisions

GET /api/v1/employees/{employee_id}/salaries returns history newest first. The first salary has no prior amount or percentage. Each later entry shows the signed percentage change rounded to two decimal places.

Read current_salary_id from the employee profile and use it as expected_salary_id in POST /api/v1/employees/{employee_id}/salaries. Replace the example ID and choose a date after the current salary date and no later than today in UTC.

```json
{
  "expected_salary_id": 42,
  "annual_salary": "55000.00",
  "effective_date": "2026-01-01",
  "reason": "Annual review"
}
```

The API inherits currency and records the signed-in HR user. A 409 means HR must check the employee status and reload the current salary before deciding whether to resubmit. Do not automatically retry a stale edit.

The opt-in PostgreSQL suite now includes a two-connection test. It commits synthetic records in a uniquely named test schema and removes the test tables and schema afterward. Use a disposable test database with schema creation privileges.

## Reporting and export

GET /api/v1/analytics/dashboard?country=India&department=Engineering returns a single active-employee snapshot. Optional filters are country, department, job_title and level. Summary and group metrics use annual USD base pay. Each band includes its lower limit and excludes its upper limit. A null upper limit means no cap. Empty selections have zero payroll and no median. The rate date identifies the synthetic USD conversion snapshot.

GET /api/v1/employees/export?is_active=true downloads a UTF-8 CSV. It accepts directory filters and sorting and includes every matching row regardless of pagination. Omitting is_active includes inactive employees. For payroll reconciliation apply the same filters as the dashboard, include only active employees, sum salary_usd and then round the total to cents. Text that could trigger spreadsheet formulas is prefixed with an apostrophe.

## Run the PayScope interface

Build before starting FastAPI. In Windows CMD from the assessment root, with Node.js 18 or newer and the backend set up as described above, run

```cmd
cd frontend
npm install
npm test
npm run build
cd ..\backend
uv run uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/ and sign in with an HR account. The API and UI share an origin. FastAPI checks for frontend/dist at startup. Rebuild after frontend changes and restart the server if it was running before the initial build. The API docs remain at /docs.

The token lives in browser memory. Refreshing the page requires signing in again. Use Sign out to revoke the active session. The dashboard uses active employees only. Directory exports include all matching statuses and pages. Summary cards round to whole dollars, while group tables show cents.
