from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal, localcontext
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import DB, active_session
from app.employee_schemas import Input
from app.models import Employee, HRSession, Salary

router = APIRouter(
    prefix="/api/v1/employees/{employee_id}/salaries",
    tags=["Salaries"],
    dependencies=[Depends(active_session)],
)


class Revision(Input):
    expected_salary_id: int = Field(gt=0)
    annual_salary: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    effective_date: date
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class SalaryEntry(BaseModel):
    id: int
    annual_salary: Decimal
    previous_salary: Decimal | None
    increment_percent: Decimal | None
    currency: str
    effective_date: date
    reason: str
    changed_by: int
    created_at: datetime


def entry(row: Salary, previous: Decimal | None) -> SalaryEntry:
    percent = None
    if previous is not None:
        with localcontext() as ctx:
            ctx.prec = 42
            percent = ((row.amount - previous) * 100 / previous).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
    return SalaryEntry(
        id=row.id,
        annual_salary=row.amount,
        previous_salary=previous,
        increment_percent=percent,
        currency=row.currency,
        effective_date=row.effective_date,
        reason=row.reason,
        changed_by=row.changed_by,
        created_at=row.created_at,
    )


@router.get("")
def salary_history(employee_id: int, db: DB) -> list[SalaryEntry]:
    if db.get(Employee, employee_id) is None:
        raise HTTPException(404, "Employee not found")
    rows = db.scalars(
        select(Salary).where(Salary.employee_id == employee_id).order_by(Salary.effective_date)
    )
    history = []
    previous = None
    for row in rows:
        history.append(entry(row, previous))
        previous = row.amount
    return history[::-1]


def revise(db: Session, employee_id: int, data: Revision, actor_id: int) -> SalaryEntry:
    # Serialize writes for this employee before reading the latest salary.
    employee = db.scalar(select(Employee).where(Employee.id == employee_id).with_for_update())
    if employee is None:
        raise HTTPException(404, "Employee not found")
    if not employee.is_active:
        raise HTTPException(409, "Cannot revise an inactive employee's salary")
    latest = db.scalar(
        select(Salary)
        .where(Salary.employee_id == employee_id)
        .order_by(Salary.effective_date.desc())
        .limit(1)
    )
    if latest is None or latest.id != data.expected_salary_id:
        raise HTTPException(409, "Salary has changed. Reload the employee before revising pay.")
    if not latest.effective_date < data.effective_date <= datetime.now(UTC).date():
        raise HTTPException(422, "Use a date after the latest entry and no later than today (UTC)")
    row = Salary(
        employee_id=employee_id,
        amount=data.annual_salary.quantize(Decimal("0.01")),
        currency=latest.currency,
        effective_date=data.effective_date,
        reason=data.reason,
        changed_by=actor_id,
    )
    db.add(row)
    db.flush()
    result = entry(row, latest.amount)
    db.commit()
    return result


@router.post("", status_code=201)
def revise_salary(
    employee_id: int, data: Revision, db: DB, session: Annotated[HRSession, Depends(active_session)]
) -> SalaryEntry:
    return revise(db, employee_id, data, session.user_id)
