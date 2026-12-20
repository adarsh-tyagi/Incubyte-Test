# Phase 5 verification

## Results from the Windows workspace

| Check | Observed result |
| --- | --- |
| Fresh npm ci in an isolated project subfolder | 71 packages installed offline from verified cache entries |
| Frontend tests and production build | 5 passed, TypeScript and esbuild completed |
| Backend tests with warnings treated as errors | 47 passed, 2 PostgreSQL tests skipped |
| Ruff | Lint and formatting passed |
| Blueprint | Local YAML parse and free-plan assertions passed. Provider validation pending |
| Chromium walkthrough | Completed against an isolated SQLite database with 10,000 synthetic employees. Local WebM playback completed in Chromium (38.48 seconds, 962 frames). |

A single local run using Python 3.13 with file-backed SQLite measured 221 ms for the dashboard and 372 ms for CSV generation. The fixture contained 10,000 employees and 15,000 salary entries. The dashboard included 9,500 active employees. The unfiltered CSV had 10,000 data rows and one header. Measurements exclude network and browser time and are not PostgreSQL benchmarks.

## Release checks still required

- Run both PostgreSQL integration tests against a disposable database. Confirm the concurrent writers produce one success and one conflict.
- Check startup logs and verify persistence across restart.
- In a fresh browser, check keyboard navigation, Escape to close dialogs and mobile layout at 390 px. Confirm the dashboard and export agree for identical filters and active status.
- Verify signed-out playback of the [Drive recording](https://drive.google.com/file/d/1RBSk90NptHMN81esTvshrqzB0-7gJtV2/view?usp=drive_link) and reviewer access to the hosted application.

Local Docker access was denied and PostgreSQL timed out. After Playwright and Chromium were installed, the recorder verified sign-in, filtering, employee creation, a 10% raise, CSV export, deactivation, preserved salary history and logout using a temporary demo account.

## Render deployment

The owner's Render dashboard showed the Docker service deployed and PostgreSQL 16 available in Singapore. The [public URL](https://payscope-incubyte.onrender.com/) returned the PayScope page title. This confirms the HTML was accessible. The authenticated workflows still need a live check.
