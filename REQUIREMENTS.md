# PayScope | Salary management for ACME

## Goal

ACME's HR manager maintains pay records for 10,000 employees across multiple countries in spreadsheets. The web application should let HR revise a salary, trace previous changes and answer questions such as "What is the median pay for senior engineers in India?" without merging spreadsheets.

## What HR can do

- **Find employees.** Sign in, search by name, employee ID or email, and sort or filter a paginated directory by country, department, job title, level, status and salary range. Export all matching rows to CSV.
- **Manage records.** Create an employee with an initial salary, edit profile details and deactivate or reactivate the employee without losing history.
- **Revise pay.** Enter a positive amount, effective date and reason. Show the original currency, prior amounts, percentage changes and who recorded each revision.
- **Compare pay.** Filter by country, department, title and level. Show active headcount, country count, annual payroll, mean, median, minimum and maximum. Compare groups and see how many salaries fall in each pay band.

## Reporting assumptions

Salary means gross annual base pay. Payroll is the sum of current salaries for active employees. Use one currency per employee and fixed, dated demo rates for USD comparisons. Label the reporting currency and rate date. Keep original amounts on profiles.

## Acceptance checks

- With 10,000 seeded records, HR can find an employee without loading the full directory. Signed-out users cannot access records, reports or exports.
- A change from 50,000 to 55,000 shows a 10% increase after reload. A rejected revision leaves both history and totals unchanged.
- Every chart reflects the same filters. Deactivation removes the employee from current totals while preserving their history. Empty groups show no median.

## Deliberate exclusions

Payroll execution, taxes, bonuses and benefits require rules beyond base pay. Employee self-service and approval chains serve other roles. Spreadsheet import needs a source format and duplicate policy. Live rates would make the same demo data produce different results over time.
