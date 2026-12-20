# AI-assisted development record

## Phase 1 | Product framing

**Tool used:** OpenAI Codex in ChatGPT Work Mode.

The initial request asked Codex to read the supplied assessment, plan the solution, keep files in the project folder and leave Git operations to the project owner. The follow-up instruction was "execute phase 1".

Codex extracted text from all three pages of the supplied PDF, proposed the product scope and wrote the [requirements](../REQUIREMENTS.md), [implementation plan](implementation-plan.md) and [architecture](architecture.md).

| Question | Proposed decision | How to check it |
| --- | --- | --- |
| How can HR answer compensation questions? | Use filters, grouped reports and pay bands. AI assists development. A chatbot adds no necessary capability for these queries. | Demonstrate the median for a selected country, title and level. |
| How should salaries in different currencies be compared? | Preserve original amounts and convert with a dated synthetic rate snapshot. | Check the mixed-currency example in the architecture notes by hand and in tests. |
| How should revisions affect payroll? | Derive current pay from the latest applicable history entry. | Add a second entry and confirm the older amount is excluded. |
| How much infrastructure is justified? | Begin with one FastAPI application and PostgreSQL. | Measure the directory and report queries with 10,000 seeded employees. |

These are design proposals. Phase 1 contains documentation only. Application tests, performance measurements and deployment checks remain pending.

For subsequent phases, record the task or prompt, AI suggestion, changes made during review, verification performed and any remaining limitations. Omit credentials and personal data.

## Phase 2 | Backend foundation

The instruction was "execute phase 2". Codex wrote health and seed tests before implementing the corresponding modules. It used a fixed random seed, a fixed reference date and synthetic market data. The seeder maps generated employee codes to database-assigned IDs so it does not depend on sequence starting values. A non-login actor identifies seeded salary entries.

The first migration contains PostgreSQL DDL compiled from the initial SQLAlchemy models. Early checks ran on SQLite while PyPI and Docker were unavailable. The project owner later verified the PostgreSQL workflow using the [backend instructions](../backend/README.md).

### Local configuration

Codex located the per-user Docker CLI, verified Compose configuration and added Pydantic Settings using cached packages. Compose and the backend share a single ignored root .env file. The integration test requires explicit opt-in and never falls back to the application DATABASE_URL. The Docker engine denied access from the agent session.

### Windows migration fix and verification

Codex reproduced the Alembic import failure. The default path parser split the Windows drive letter and the space in the project folder name. Setting `path_separator = os` in `alembic.ini` preserved the complete backend path. Offline SQL generation then succeeded.

The project owner confirmed revision `0001 (head)`, no pending schema changes and a successful seed of 10,000 employees. All 10 tests passed in 9.73 seconds, including the PostgreSQL upgrade, repeat seed and downgrade test. Starlette emitted one warning about its TestClient adapter.

### Phase 2 cleanup

Codex organized imports, simplified seed data construction and formatted the backend. The health test now uses HTTPX's ASGI transport directly to exercise the endpoint without the deprecated adapter. No dependencies changed.

The lockfile check, Ruff lint and formatting checks passed. With warnings treated as errors, 9 tests passed and the opt-in PostgreSQL test was skipped. The full PostgreSQL run above preceded this cleanup.

## Phase 3A | HR authentication

Codex wrote the endpoint tests first and confirmed that the authentication module was missing. PyPI was unreachable and Argon2 was unavailable locally. The implementation uses Python scrypt with random salts and a versioned hash format. PyJWT signs 30-minute bearer tokens. The active session lookup adds a database read but allows immediate logout without retaining raw tokens.

The login, identity, logout, invalid credential, audit account and expired token checks passed on SQLite. The full local run had 14 passes and one skipped PostgreSQL test. Ruff, lockfile validation and offline migration SQL generation passed. The live database connection timed out, so revision 0002 still needs verification on PostgreSQL.

## Phase 3B | Employee management

Codex wrote API tests before adding routes. The first request returned 404 instead of the expected 401. All five operations now require an active HR session. A database trigger forced salary insertion to fail in a SQLite test, verifying that the employee insert rolled back. The directory selects the latest applicable salary and uses employee ID to break sorting ties.

A SQLite run with 10,000 employees and 15,000 salary entries returned 10,000 distinct directory records and 9,500 active records. The test suite passed 20 tests with warnings treated as errors. The opt-in PostgreSQL test now also checks directory totals and salary sorting and was skipped in this run.

## Phase 3C | Salary revisions

The first test exposed a missing current salary ID on employee responses. Codex added it so a revision can identify exactly which salary HR reviewed. A PostgreSQL employee row lock serializes revisions, and the ID check rejects stale requests even when their proposed dates differ. Percentage changes are computed from the original amounts.

All 13 salary API cases passed locally, including a decrease, stale submission, inactive employee, invalid dates and attempts to override currency or actor. The complete run passed 33 tests with warnings treated as errors. PostgreSQL connectivity timed out. The migration test and new two-writer test remain unverified in this session.

## Phase 3D | Analytics and export

The initial dashboard test returned 404. Codex added one dashboard response so all breakdowns share a single population. SQL selects current pay and applies filters. Python computes exact decimal statistics over the selected columns. At 10,000 employees the implementation keeps those values and the generated CSV in memory. Revisit database aggregation and streaming if data volume grows.

The first full export did not reconcile because individual amounts had been rounded. The revised CSV preserves fractional cents. An in-memory SQLite check produced 10,000 unique employee codes. The 9,500 active salaries summed to USD 582,938,549.778, matching dashboard payroll of USD 582,938,549.78 after rounding. A regression test checks the fractional amount. PostgreSQL timed out from the agent session, so live reporting verification is pending.

## Phase 4 | React interface

Codex built a React and TypeScript interface for HR sign-in, reporting, filtered export, employee profiles and salary history. The static build uses esbuild and FastAPI, keeping the browser and API on one origin. The interface uses custom CSS and native controls. It keeps tokens in memory and sends the viewed salary ID when submitting a revision. Conflicts offer a reload action.

The npm registry was unreachable. Cached React 18.2, TypeScript 4.9.3, esbuild 0.14.38 and jsdom 16.7 were used for local validation. The manifest targets newer esbuild and jsdom versions. A clean install and lockfile remain pending. An initial simulated browser test caught a missing React import. After correction five frontend tests passed. A separate DOM check ran the built UI against FastAPI with an isolated seeded SQLite database, including login, dashboard, directory, history and logout. Chrome failed to launch, so real browser visual and keyboard checks remain pending. The backend run passed 42 tests with two PostgreSQL tests skipped.

## Phase 5 | Verification and deployment preparation

The owner chose free Render hosting and requested a project-level README. Codex prepared a Docker build, a free-plan Blueprint, an opt-in demo bootstrap and a local walkthrough recorder. The deployment tests initially failed because the bootstrap was missing. The implementation now accepts Render PostgreSQL URLs with the installed psycopg driver and preserves demo accounts on restart.

A clean offline npm install exposed missing integrity metadata for 11 packages. Codex verified cached archives against their recorded hashes and restored the missing entries. Clean installation, tests and build then succeeded. See [verification](verification.md) for results, sample timings and outstanding checks. The repository owner handles all Git operations.
