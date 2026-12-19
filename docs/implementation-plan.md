# PayScope implementation plan

The [product requirements](../REQUIREMENTS.md) define the first release. The assessment requires a working web UI, relational storage, 10,000 seeded employees, meaningful tests, AI-assisted development, incremental history, deployment and a video demo. The specific workflows and technology choices are project decisions.

## Delivery sequence

Each row is a review point. For each behavior, write a failing test, implement the smallest passing change, then refactor and rerun the affected suite. Keep tests with the behavior they describe. The project owner handles all Git operations.

| Phase | Deliverable | Evidence before moving on |
| --- | --- | --- |
| 1. Product framing | Requirements, [architecture](architecture.md) and [AI record](ai-usage.md) | Scope, exclusions and reporting rules are explicit. |
| 2. Foundation | FastAPI health endpoint, PostgreSQL, Alembic migrations and seeded data | A fresh database migrates successfully. A fixed seed and reference date produce exactly 10,000 employees across countries. A repeat run cannot duplicate them. |
| 3a. Employee records | HR login, employee creation, search, filters, pagination and status changes | Reject unauthorized access and duplicate emails. Roll back employee creation if initial pay fails. Verify stable ordering when names match. |
| 3b. Compensation | Salary history, revisions and USD conversion | Test invalid amounts, dates, simultaneous edits and missing rates. Confirm that each employee contributes once to payroll. |
| 3c. Reporting | Summary, group comparisons, pay bands and filtered CSV | Reconcile results against hand-calculated examples. Check that export includes matches beyond page one. |
| 4. Web UI | React login, directory, employee profile, revision form and dashboard | Test form errors, loading, empty results and refresh after edits. Check keyboard navigation and narrow screens. |
| 5a. Verification | Browser tests, query measurements and reproducible setup | Run the full suite from a clean setup. Record dataset size, environment, timings and any unresolved issues. |
| 5b. Delivery | Deployed app, README and recorded walkthrough | Open the deployed URL in a fresh session, verify persistence, play back the recording and confirm reviewer access. |

## Demonstration scenario

Sign in, filter to senior engineers in India and note the headcount and payroll. Open one matching employee, record a raise and verify the history after reload. Return to the same filters. Headcount should stay constant and payroll should rise by the converted difference. Deactivate the employee and verify that history remains accessible.

## Submission checklist

- Include local setup, migration, seed and test commands, demo access instructions and links to the deployed app and video in the README.
- Review the AI record and performance notes against actual results. Use synthetic data only.
- The project owner reviews the incremental history and replies to the original email with the repository link.
