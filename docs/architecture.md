# PayScope architecture

**Status** Proposed design for the [first release](../REQUIREMENTS.md).

## Request flow

React and TypeScript render the HR workspace. TanStack Query fetches paginated records and aggregate reports from FastAPI under `/api/v1`. FastAPI validates requests with Pydantic and checks the HR session before accessing employee data. SQLAlchemy executes queries against PostgreSQL. Alembic manages schema changes.

One backend keeps employee creation and salary updates within a single database transaction. At 10,000 employees, the first performance question is how much work each query does. Measure that before adding caches or separate services.

## Data and ownership

| Area | Stored data | Rule |
| --- | --- | --- |
| Employee | Unique code and email, name, country, department, title, level, joining date and status | Deactivation preserves salary history. |
| Salary history | Employee, annual amount, currency, effective date, reason, HR user and recording time | Append revisions. Enforce positive amounts and unique employee/date pairs. |
| Exchange rates | Currency, USD per local unit and snapshot date | Use one complete dated snapshot per report, including USD at 1. |
| HR access | HR identity, password hash and session metadata | Restrict records, analytics and exports to authenticated HR sessions. |

## Writing a revision

1. Receive the proposed change and the ID of the salary HR viewed. Lock the employee row within a transaction and read the latest salary again.
2. Reject stale edits, inactive employees, currency changes and dates outside the supported range. Initial pay starts on the joining date. Each revision must be later than the previous entry and no later than today in UTC.
3. Insert the revision with the signed-in HR user's ID. Commit before refreshing the profile, directory and reports. A failed write leaves the previous state intact.

The first release permits one salary entry per employee per day. Scheduling, same-day corrections and currency transfers need separate rules for preserving history.

## Reading and comparing salaries

Use one shared query to select the latest applicable salary per employee, then apply filters. The directory allows inactive records. Reports include active employees only. Use PostgreSQL NUMERIC and Python Decimal for money. Multiply each amount by its USD rate before filtering by USD range or aggregating. Round only for display. A missing rate must produce an explicit error to prevent understated totals.

**Worked test case.** At a synthetic rate of 0.012 USD per INR, INR 1,000,000 contributes USD 12,000. With a second salary of USD 18,000, payroll is USD 30,000 and median pay is USD 15,000. An older salary for either employee must leave both figures unchanged.

For empty results return zero headcount and payroll, with no values for mean, median or extremes. Use non-overlapping pay bands with inclusive lower and exclusive upper bounds.

## Verification and operations

- Use Pytest for business rules and real PostgreSQL integration tests for constraints, concurrent updates and report queries. Use Vitest and React Testing Library for UI behavior and Playwright for the main HR journey.
- Start with the unique employee/date index for salary lookup. Add a stable employee ID tie-breaker to directory sorts. Inspect query plans on seeded data before adding further indexes.
- Use Docker Compose for local setup. Keep credentials outside source files. Deploy with persistent PostgreSQL and synthetic data. Confirm hosting availability before choosing a provider.
