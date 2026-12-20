from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class HRUser(Base):
    __tablename__ = "hr_users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str | None]  # Null for the non-login seed actor.


class HRSession(Base):
    __tablename__ = "hr_sessions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("hr_users.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(unique=True)
    email: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    country: Mapped[str]
    department: Mapped[str]
    job_title: Mapped[str]
    level: Mapped[str]
    joining_date: Mapped[date]
    is_active: Mapped[bool]


class ExchangeRate(Base):
    __tablename__ = "exchange_rates"
    __table_args__ = (CheckConstraint("usd_per_unit > 0", name="positive_rate"),)

    currency: Mapped[str] = mapped_column(String(3), primary_key=True)
    snapshot_date: Mapped[date] = mapped_column(primary_key=True)
    usd_per_unit: Mapped[Decimal] = mapped_column(Numeric(18, 8))


class Salary(Base):
    __tablename__ = "salary_history"
    __table_args__ = (
        UniqueConstraint("employee_id", "effective_date", name="one_salary_per_day"),
        CheckConstraint("amount > 0", name="positive_salary"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3))
    effective_date: Mapped[date]
    reason: Mapped[str]
    changed_by: Mapped[int] = mapped_column(ForeignKey("hr_users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
