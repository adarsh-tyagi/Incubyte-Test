"""Active salary reporting and the full filtered employee export."""

import csv
from bisect import bisect_right
from collections import defaultdict
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from io import StringIO
from statistics import median
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy import select

from app.auth import DB, active_session
from app.employee_schemas import DirectoryQuery, Input, Label
from app.employees import filtered_employees, ordered_employees, rate_date

router = APIRouter(prefix="/api/v1", tags=["Reports"], dependencies=[Depends(active_session)])
BAND_LIMITS = (25000, 50000, 75000, 100000, 150000, 200000)


class ReportFilters(Input):
    country: Label | None = None
    department: Label | None = None
    job_title: Label | None = None
    level: Label | None = None


class Metrics(BaseModel):
    headcount: int
    payroll: Decimal
    mean: Decimal | None
    median: Decimal | None
    minimum: Decimal | None
    maximum: Decimal | None


class Summary(Metrics):
    country_count: int


class Group(Metrics):
    name: str


class Band(BaseModel):
    lower: int
    upper: int | None
    headcount: int


class Dashboard(BaseModel):
    currency: str = "USD"
    rate_date: date | None
    summary: Summary
    by_country: list[Group]
    by_department: list[Group]
    by_job_title: list[Group]
    by_level: list[Group]
    bands: list[Band]


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def metrics(values: list[Decimal]) -> dict:
    total = sum(values, Decimal(0))
    return {
        "headcount": len(values),
        "payroll": money(total),
        "mean": money(total / len(values)) if values else None,
        "median": money(median(values)) if values else None,
        "minimum": money(min(values)) if values else None,
        "maximum": money(max(values)) if values else None,
    }


@router.get("/analytics/dashboard")
def dashboard(db: DB, filters: Annotated[ReportFilters, Query()]) -> Dashboard:
    """Compare active employees using a single dated USD snapshot."""
    query = DirectoryQuery(**filters.model_dump(), is_active=True)
    current = filtered_employees(db, query).subquery()
    dimensions = ("country", "department", "job_title", "level")
    groups = {field: defaultdict(list) for field in dimensions}
    amounts = []
    counts = [0] * (len(BAND_LIMITS) + 1)
    snapshot = None
    # Fetch only reporting fields. Keep full precision until after aggregation.
    stmt = current.select().with_only_columns(
        *(current.c[key] for key in dimensions), current.c.salary_usd, current.c.rate_date
    )
    for row in db.execute(stmt).mappings():
        amount = row["salary_usd"]
        if amount is None:
            raise HTTPException(503, "Missing exchange rate")
        snapshot = row["rate_date"]
        amounts.append(amount)
        counts[bisect_right(BAND_LIMITS, amount)] += 1
        for field in dimensions:
            groups[field][row[field]].append(amount)

    breakdowns = {
        f"by_{field}": [
            Group(name=name, **metrics(values)) for name, values in sorted(group.items())
        ]
        for field, group in groups.items()
    }
    return Dashboard(
        rate_date=snapshot or db.scalar(select(rate_date)),
        summary=Summary(country_count=len(groups["country"]), **metrics(amounts)),
        bands=[
            Band(lower=low, upper=high, headcount=count)
            for low, high, count in zip(
                (0, *BAND_LIMITS), (*BAND_LIMITS, None), counts, strict=True
            )
        ],
        **breakdowns,
    )


CSV_FIELDS = (
    "code",
    "name",
    "email",
    "country",
    "department",
    "job_title",
    "level",
    "joining_date",
    "is_active",
    "annual_salary",
    "currency",
    "salary_usd",
    "rate_date",
)


def csv_cell(value):
    if isinstance(value, Decimal):
        # Keep sub-cent conversions so summing the export reproduces payroll.
        return format(value, ".2f") if value == money(value) else format(value, "f")
    # Spreadsheet software can interpret user-entered text as a formula even when quoted.
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


@router.get(
    "/employees/export",
    response_class=Response,
    responses={200: {"content": {"text/csv": {"schema": {"type": "string"}}}}},
)
def export_employees(db: DB, filters: Annotated[DirectoryQuery, Query()]) -> Response:
    """Download all matching employees. Page and page_size do not limit the file."""
    stmt = ordered_employees(filtered_employees(db, filters), filters)
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(CSV_FIELDS)
    for row in db.execute(stmt.execution_options(yield_per=500)).mappings():
        if row["salary_usd"] is None:
            raise HTTPException(503, "Missing exchange rate")
        writer.writerow(csv_cell(row[key]) for key in CSV_FIELDS)
    return Response(
        content=output.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="employees.csv"',
            "Cache-Control": "no-store",
        },
    )
