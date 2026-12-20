# Phase 5 verification

## Results from the Windows workspace

| Check | Observed result |
| --- | --- |
| Fresh npm ci in an isolated project subfolder | 71 packages installed offline from verified cache entries |
| Frontend tests and production build | 5 passed, TypeScript and esbuild completed |
| Backend tests with warnings treated as errors | 47 passed, 2 PostgreSQL tests skipped |
| Ruff | Lint and formatting passed |
| Blueprint | Local YAML parse and free-plan assertions passed. Provider validation pending |
| Demo server | Temporary SQLite database seeded and started. Browser steps pending |

A single local run using Python 3.13 with file-backed SQLite measured 221 ms for the dashboard and 372 ms for CSV generation. The fixture contained 10,000 employees and 15,000 salary entries. The dashboard included 9,500 active employees. The unfiltered CSV had 10,000 data rows and one header. Measurements exclude network and browser time and are not PostgreSQL benchmarks.

## Release checks still required

- Run both PostgreSQL integration tests against a disposable database. Confirm the concurrent writers produce one success and one conflict.
- Build the Docker image and verify the Render Blueprint with the deployed branch. Check startup logs and verify persistence across restart.
- In a fresh browser, check keyboard navigation, Escape to close dialogs and mobile layout at 390 px. Confirm the dashboard and export agree for identical filters and active status.
- Play the recorded WebM end to end and confirm no real credentials or personal data appear. Verify reviewer access to the service and video before submitting.

The sandbox denied Docker engine access and PostgreSQL timed out. Edge and Chrome could not launch in this environment. Playwright was unavailable offline. No public service, account or video was created during these checks.
