from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import DB, active_session
from app.employee_schemas import (
    DirectoryPage,
    DirectoryQuery,
    EmployeeCreate,
    EmployeeView,
    ProfileUpdate,
    StatusUpdate,
)
from app.models import Employee, ExchangeRate, HRSession, Salary

router = APIRouter(
    prefix="/api/v1/employees", tags=["Employees"], dependencies=[Depends(active_session)]
)
rate_date = select(func.max(ExchangeRate.snapshot_date)).scalar_subquery()
usd = Salary.amount * ExchangeRate.usd_per_unit


def current_employees():
    latest = (
        select(func.max(Salary.effective_date))
        .where(Salary.employee_id == Employee.id, Salary.effective_date <= datetime.now(UTC).date())
        .correlate(Employee)
        .scalar_subquery()
    )
    return (
        select(
            *Employee.__table__.columns,
            Salary.id.label("current_salary_id"),
            Salary.currency,
            Salary.amount.label("annual_salary"),
            usd.label("salary_usd"),
            ExchangeRate.snapshot_date.label("rate_date"),
        )
        .join_from(
            Employee,
            Salary,
            and_(Salary.employee_id == Employee.id, Salary.effective_date == latest),
        )
        .outerjoin(
            ExchangeRate,
            and_(ExchangeRate.currency == Salary.currency, ExchangeRate.snapshot_date == rate_date),
        )
    )


def detail(db: Session, employee_id: int) -> EmployeeView:
    row = db.execute(current_employees().where(Employee.id == employee_id)).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Employee not found")
    if row["rate_date"] is None:
        raise HTTPException(503, "Missing exchange rate")
    return EmployeeView.model_validate(row)


def filtered_employees(db: Session, filters: DirectoryQuery):
    low, high = filters.min_salary_usd, filters.max_salary_usd
    if low is not None and high is not None and low > high:
        raise HTTPException(422, "Minimum salary exceeds maximum")
    stmt = current_employees()
    if filters.search:
        stmt = stmt.where(
            or_(
                *(
                    col.icontains(filters.search, autoescape=True)
                    for col in (Employee.name, Employee.code, Employee.email)
                )
            )
        )
    for key in ("country", "department", "level", "job_title", "is_active"):
        value = getattr(filters, key)
        if value is not None:
            stmt = stmt.where(getattr(Employee, key) == value)
    if (
        db.scalar(
            stmt.with_only_columns(Employee.id).where(ExchangeRate.currency.is_(None)).limit(1)
        )
        is not None
    ):
        raise HTTPException(503, "Missing exchange rate")
    if low is not None:
        stmt = stmt.where(usd >= low)
    if high is not None:
        stmt = stmt.where(usd <= high)
    return stmt


def ordered_employees(stmt, filters: DirectoryQuery):
    order = usd if filters.sort_by == "salary_usd" else getattr(Employee, filters.sort_by)
    if filters.direction == "desc":
        order = order.desc()
    return stmt.order_by(order, Employee.id)


@router.get("")
def directory(db: DB, filters: Annotated[DirectoryQuery, Query()]) -> DirectoryPage:
    stmt = filtered_employees(db, filters)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    page = (
        ordered_employees(stmt, filters)
        .limit(filters.page_size)
        .offset((filters.page - 1) * filters.page_size)
    )
    return DirectoryPage(
        total=total,
        page=filters.page,
        page_size=filters.page_size,
        items=db.execute(page).mappings().all(),
    )


@router.get("/{employee_id}")
def get_employee(employee_id: int, db: DB) -> EmployeeView:
    return detail(db, employee_id)


def save(db: Session, employee: Employee, initial: Salary | None = None) -> EmployeeView:
    try:
        db.add(employee)
        db.flush()
        if initial is not None:
            initial.employee_id = employee.id
            db.add(initial)
            db.flush()
        result = detail(db, employee.id)
        db.commit()
        return result
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            409, "Employee code, email or salary conflicts with existing data"
        ) from exc


@router.post("", status_code=201)
def create_employee(
    data: EmployeeCreate, db: DB, session: Annotated[HRSession, Depends(active_session)]
) -> EmployeeView:
    if (
        db.scalar(
            select(ExchangeRate.currency).where(
                ExchangeRate.snapshot_date == rate_date, ExchangeRate.currency == data.currency
            )
        )
        is None
    ):
        raise HTTPException(422, "Unsupported currency")
    employee = Employee(**data.model_dump(exclude={"currency", "annual_salary"}), is_active=True)
    initial = Salary(
        amount=data.annual_salary,
        currency=data.currency,
        effective_date=data.joining_date,
        reason="Initial salary",
        changed_by=session.user_id,
    )
    return save(db, employee, initial)


def update(db: Session, employee_id: int, data: ProfileUpdate | StatusUpdate) -> EmployeeView:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(404, "Employee not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(employee, field, value)
    return save(db, employee)


@router.patch("/{employee_id}")
def edit_profile(employee_id: int, data: ProfileUpdate, db: DB) -> EmployeeView:
    return update(db, employee_id, data)


@router.patch("/{employee_id}/status")
def change_status(employee_id: int, data: StatusUpdate, db: DB) -> EmployeeView:
    return update(db, employee_id, data)
