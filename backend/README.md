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
