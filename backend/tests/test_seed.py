from datetime import date

import pytest
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.exc import IntegrityError

from app.models import Base, Employee, ExchangeRate, Salary
from scripts.seed import generate, seed


@pytest.fixture
def db():
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def enable_constraints(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        yield connection
    engine.dispose()


def test_repeatable_dataset():
    employees, salaries = generate()
    assert (employees, salaries) == generate()
    assert len(employees) == len({e["code"] for e in employees}) == 10_000
    assert len({e["country"] for e in employees}) == 8
    assert {s["employee_id"] for s in salaries} == set(range(1, 10_001))
    assert all(s["effective_date"] <= date(2026, 1, 1) for s in salaries)


def test_repeat_seed_preserves_records(db):
    assert seed(db)
    assert not seed(db)
    assert db.scalar(select(func.count()).select_from(Employee)) == 10_000
    assert db.scalar(select(func.count()).select_from(Salary)) == 15_000
    assert db.scalar(select(func.count()).select_from(ExchangeRate)) == 8


@pytest.mark.parametrize("change", [{"amount": 0}, {"amount": -1}, {}, {"employee_id": 99999}])
def test_constraints(db, change):
    seed(db, count=1)
    record = generate(1)[1][0]
    with pytest.raises(IntegrityError):
        db.execute(Salary.__table__.insert(), {**record, **change})
