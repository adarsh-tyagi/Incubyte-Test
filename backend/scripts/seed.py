"""Populate a fresh demo database in one transaction."""

from datetime import date, timedelta
from decimal import Decimal
from random import Random

from sqlalchemy import insert, select

from app.db import get_engine
from app.models import Employee, ExchangeRate, HRUser, Salary

AS_OF = date(2026, 1, 1)
# Synthetic USD per unit and local annual base pay.
MARKETS = [
    ("India", "INR", "0.012", 900000),
    ("United States", "USD", "1", 80000),
    ("United Kingdom", "GBP", "1.25", 45000),
    ("Canada", "CAD", "0.72", 70000),
    ("Germany", "EUR", "1.08", 52000),
    ("Australia", "AUD", "0.65", 78000),
    ("Singapore", "SGD", "0.75", 64000),
    ("Japan", "JPY", "0.0067", 5000000),
]
ROLES = [
    ("Engineering", "Software Engineer", 120),
    ("Finance", "Accountant", 95),
    ("Product", "Product Manager", 115),
    ("Marketing", "Marketing Analyst", 90),
    ("People", "HR Specialist", 85),
    ("Sales", "Account Executive", 100),
    ("Design", "Product Designer", 105),
    ("Support", "Support Specialist", 80),
]


def generate(count=10_000):
    rng = Random(42)
    employees, salaries = [], []
    for i in range(1, count + 1):
        country, currency, _, base = rng.choice(MARKETS)
        department, title, weight = rng.choice(ROLES)
        level, factor = rng.choice([("Junior", 80), ("Mid", 100), ("Senior", 140), ("Lead", 170)])
        joined = AS_OF - timedelta(days=rng.randint(400, 3600))
        first = rng.choice(
            [
                "Arun",
                "Priya",
                "Alex",
                "Taylor",
                "Mei",
                "Kai",
                "Sam",
                "Noor",
                "Hana",
                "Luca",
                "Ava",
                "Dev",
            ]
        )
        last = rng.choice(
            [
                "Shah",
                "Li",
                "Park",
                "Brown",
                "Singh",
                "Chen",
                "Smith",
                "Rao",
                "Silva",
                "Khan",
                "Garcia",
            ]
        )
        employees.append(
            {
                "code": f"EMP{i:05}",
                "email": f"employee{i}@example.invalid",
                "name": f"{first} {last}",
                "country": country,
                "department": department,
                "job_title": title,
                "level": level,
                "joining_date": joined,
                "is_active": i % 20 != 0,
            }
        )
        amount = Decimal(base * weight * factor * rng.randint(85, 115) // 1_000_000)
        initial = {
            "employee_id": i,
            "currency": currency,
            "amount": amount,
            "effective_date": joined,
            "reason": "Initial salary",
            "changed_by": 1,
        }
        salaries.append(initial)
        if i % 2 == 0:
            salaries.append(
                {
                    **initial,
                    "amount": round(amount * Decimal("1.10")),
                    "effective_date": joined + timedelta(days=365),
                    "reason": "Annual review",
                }
            )
    return employees, salaries


def seed(connection, count=10_000):
    if any(
        connection.scalar(select(model.id).limit(1)) is not None for model in (Employee, HRUser)
    ):
        return False
    if connection.scalar(select(ExchangeRate.currency).limit(1)) is not None:
        return False

    employees, salaries = generate(count)
    actor = connection.scalar(
        insert(HRUser).values(email="seed@example.invalid").returning(HRUser.id)
    )
    connection.execute(
        insert(ExchangeRate),
        [
            {"currency": code, "snapshot_date": AS_OF, "usd_per_unit": Decimal(rate)}
            for _, code, rate, _ in MARKETS
        ],
    )
    ids = dict(
        connection.execute(insert(Employee).returning(Employee.code, Employee.id), employees).all()
    )
    for row in salaries:
        row["employee_id"] = ids[employees[row["employee_id"] - 1]["code"]]
        row["changed_by"] = actor
    connection.execute(insert(Salary), salaries)
    return True


if __name__ == "__main__":
    with get_engine().begin() as db:
        populated = seed(db)
    print("Seeded 10,000 employees." if populated else "Nonempty database left unchanged.")
