# PayScope

[Open PayScope](https://payscope-incubyte.onrender.com/) · [Watch the 38-second walkthrough](https://drive.google.com/file/d/1RBSk90NptHMN81esTvshrqzB0-7gJtV2/view?usp=drive_link) · [API documentation](https://payscope-incubyte.onrender.com/docs)

Sign in with the reviewer credentials supplied privately. The first request may take about a minute if the free Render service is asleep.

PayScope helps ACME's HR team manage annual base salaries for 10,000 employees across eight countries. HR can compare pay across roles, trace salary changes and export a filtered directory without combining spreadsheets.

[Requirements](REQUIREMENTS.md) · [Architecture](docs/architecture.md) · [Delivery plan](docs/implementation-plan.md) · [AI-assisted development](docs/ai-usage.md) · [Verification](docs/verification.md)

## Try the product

Sign in with an HR account. In **Overview**, select India, Engineering and Senior to compare median pay with the department average. Clear the filters to return to the company view. In **Employees**, search by code, name or email. Open a profile to edit details, review changes or record a new salary. Deactivation keeps salary history and removes that employee from active payroll.

- Reports count active employees once, using their latest effective salary. The directory includes inactive employees unless filtered.
- Profiles show the original currency. Comparisons use fixed, dated synthetic USD rates. Export keeps fractional cents so totals reconcile after rounding.
- A manager who submits an outdated salary revision receives a conflict and must reload before trying again.
- All seed records are synthetic. Use this assessment with demo data only.

## Run locally on Windows

Use Command Prompt from the project root. Install Python 3.11 or later, uv, Node.js 22 with npm, and Docker Desktop with Linux containers. PostgreSQL runs in Docker.

### 1. Configure a fresh checkout

```cmd
if not exist .env copy .env.example .env
notepad .env
```

Set POSTGRES_PASSWORD to a unique random value before the first database startup. Leave JWT_SECRET empty for the generator. Keep an existing password if a database volume already exists. Never commit .env or include its contents in a recording.

### 2. Build the UI and initialize the database

```cmd
docker compose up -d --wait db
cd frontend
npm ci
npm run build
cd ..\backend
uv sync --locked
uv run python -m scripts.init_secret
uv run alembic upgrade head
uv run alembic check
uv run python -m scripts.seed
uv run python -m scripts.create_hr
uv run uvicorn app.main:app --reload
```

Create a reviewer account once, after seeding. The prompt accepts a password of at least 15 characters. Restarting later only requires starting the database and the API. Rebuild the UI after frontend changes.

Open [PayScope](http://127.0.0.1:8000/) or [API documentation](http://127.0.0.1:8000/docs). FastAPI serves the compiled React application and the API on one origin. A browser refresh clears the in-memory token. Sign out to revoke a session immediately.

## Test

Run from the project root in a second CMD window. Use only a local development database for the opt-in PostgreSQL tests. They create isolated schemas, including one committed fixture for two concurrent writers.

```cmd
cd frontend
npm test
npm run build
cd ..\backend
uv run ruff check .
uv run ruff format --check .
set "RUN_LOCAL_POSTGRES_TESTS=true"
uv run pytest -q -W error
set "RUN_LOCAL_POSTGRES_TESTS="
```

Without the opt-in flag or TEST_DATABASE_URL, two PostgreSQL tests skip. See [backend instructions](backend/README.md) for request examples, configuration and the test database override.

## Deploy a free Render demo

The [Blueprint](render.yaml) specifies one free Docker web service and one free PostgreSQL database in Singapore. The [Dockerfile](Dockerfile) builds and tests the React UI, then packages the static files with FastAPI. No separate frontend host is required.

1. Once this version is on [GitHub](https://github.com/adarsh-tyagi/Incubyte-Test), open the [Render dashboard](https://dashboard.render.com/), select **New → Blueprint**, and connect the repository. Select the branch containing render.yaml.
2. Choose a workspace with an available free database. Confirm that both resources show **Free** and the quoted cost is zero. Stop if Render requires a paid plan.
3. Enter DEMO_EMAIL and a unique DEMO_PASSWORD of at least 15 characters in Render. Use a dedicated reviewer identity. Render supplies DATABASE_URL and generates JWT_SECRET. Do not upload the local .env.
4. Apply the Blueprint. Startup runs migrations under a PostgreSQL advisory lock, seeds an empty demo database and creates the reviewer only if missing. Restarts preserve edits. Changing DEMO_PASSWORD does not reset an existing account.
5. Open the service URL in a private window. Check /health, login, headcount, CSV download, salary revision and logout. Confirm a saved edit persists after restart. Share reviewer credentials privately.

Automatic deploys are disabled. Manually deploy the desired revision after review. Free Render web services sleep after inactivity and free PostgreSQL expires after 30 days. Schedule the demo within that window. See [Render free limits](https://render.com/docs/free) and [Blueprint settings](https://render.com/docs/blueprint-spec).

## Record the walkthrough

Build the frontend first. From the project root in CMD, run the following. If Chromium is already installed in the root .playwright directory, skip the install command.

```cmd
set "PLAYWRIGHT_BROWSERS_PATH=%CD%\.playwright"
cd backend
uv run --with playwright playwright install chromium
uv run --with playwright python -m scripts.record_demo
```

The recorder launches an isolated server with a temporary SQLite database and a random demo password. It signs in, filters the dashboard, creates an employee, verifies a 10% raise, checks the CSV, deactivates the employee and signs out. The silent recording is written to the project root as `PayScope-demo-<timestamp>.webm`. Review playback before sharing. Neither local PostgreSQL nor Render is used by this recording.

## Engineering choices

| Area | Approach |
| --- | --- |
| UI | React, TypeScript, esbuild, native forms and custom CSS |
| API | FastAPI, Pydantic, SQLAlchemy and Alembic |
| Storage | PostgreSQL with effective-dated salary history and database uniqueness constraints |
| Authentication | Scrypt password hashes and 30-minute signed bearer tokens checked against server-side sessions |
| Concurrency | Lock the employee row and verify the expected salary ID before inserting a revision |
| Reporting | SQL filters and current salary selection, then decimal arithmetic and grouped statistics in Python |

Payroll execution, taxes, bonuses, live FX rates and employee self-service are outside the assessment scope. Before use with real data, review login throttling, access controls, retention, backups and operational monitoring.
