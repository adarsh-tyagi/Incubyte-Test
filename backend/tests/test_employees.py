from datetime import date

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.auth import active_session
from app.db import get_session
from app.main import app
from app.models import Base, Employee, HRSession, HRUser, Salary
from scripts.seed import seed

pytestmark = pytest.mark.anyio
DATA = {
    "code": "AC42",
    "email": "Sam@acme.org",
    "name": "Sam Lee",
    "country": "India",
    "department": "Engineering",
    "job_title": "Developer",
    "level": "Senior",
    "joining_date": "2024-01-01",
    "currency": "INR",
    "annual_salary": "1000000.00",
}


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(text("PRAGMA foreign_keys=ON"))
        seed(conn, count=2)
        conn.execute(HRUser.__table__.insert(), {"id": 3, "email": "hr@example.org"})
    yield engine
    engine.dispose()


@pytest.fixture
async def client(engine):
    def session():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_session] = session
    app.dependency_overrides[active_session] = lambda: HRSession(user_id=3)
    try:
        async with AsyncClient(
            follow_redirects=True,
            transport=ASGITransport(app=app),
            base_url="http://test/api/v1/employees/",
        ) as http:
            yield http
    finally:
        app.dependency_overrides.pop(get_session)
        app.dependency_overrides.pop(active_session, None)


async def test_protected(client):
    del app.dependency_overrides[active_session]
    for method, path in [
        ("GET", ""),
        ("POST", ""),
        ("GET", "1"),
        ("PATCH", "1"),
        ("PATCH", "1/status"),
    ]:
        assert (await client.request(method, path, json=DATA)).status_code == 401


async def test_lifecycle(client, engine):
    result = await client.post("", json=DATA)
    assert result.status_code == 201
    key = str(result.json()["id"])
    assert result.json()["email"] == "sam@acme.org"
    assert (await client.patch(key, json={"name": "Taylor"})).json()["name"] == "Taylor"
    for active in [False, True]:
        assert (await client.patch(key + "/status", json={"is_active": active})).json()[
            "is_active"
        ] is active
        assert (await client.get(key)).json()["annual_salary"] == "1000000.00"
    with Session(engine) as db:
        salary = db.scalars(select(Salary).where(Salary.employee_id == int(key))).one()
        assert salary.changed_by == 3 and salary.effective_date == date(2024, 1, 1)
    assert (await client.get("999")).status_code == 404


async def test_duplicates_and_validation(client):
    assert (await client.post("", json=DATA)).status_code == 201
    for change in [{"code": "AC43", "email": "sam@acme.org"}, {"email": "other@example.org"}]:
        assert (await client.post("", json=DATA | change)).status_code == 409
    for change in [
        {"annual_salary": 0},
        {"annual_salary": "1.555"},
        {"currency": "ZZZ"},
        {"joining_date": "2999-01-01"},
        {"name": " "},
        {"email": "bad"},
    ]:
        assert (await client.post("", json=DATA | change)).status_code == 422
    for change in [{}, {"name": None}, {"annual_salary": 33}]:
        assert (await client.patch("1", json=change)).status_code == 422
    assert (await client.patch("1", json={"email": "SAM@acme.org"})).status_code == 409


async def test_atomic_creation(client, engine):
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TRIGGER reject_salary BEFORE INSERT ON salary_history BEGIN SELECT RAISE(ABORT,'rejected'); END"
            )
        )
    assert (await client.post("", json=DATA)).status_code == 409
    with Session(engine) as db:
        assert not db.scalar(select(Employee).where(Employee.code == "AC42"))


async def test_directory(client):
    for i in range(2):
        result = await client.post("", json=DATA | {"code": f"AC{i}", "email": f"sam{i}@acme.org"})
        assert result.status_code == 201
    for query, expected in [("sam lee", 2), ("AC0", 1), ("sam1@acme.org", 1), ("%", 0)]:
        assert (await client.get("", params={"search": query})).json()["total"] == expected
    params = {
        "search": "@acme.org",
        "country": "India",
        "department": "Engineering",
        "job_title": "Developer",
        "level": "Senior",
        "is_active": True,
        "min_salary_usd": 11999,
        "max_salary_usd": 12001,
        "page_size": 1,
    }
    first = (await client.get("", params=params)).json()
    second = (await client.get("", params=params | {"page": 2})).json()
    assert first["total"] == 2 and len(first["items"]) == 1
    assert first["items"][0]["id"] < second["items"][0]["id"]
    assert (await client.get("", params=params | {"country": "Canada"})).json()["total"] == 0
    assert (await client.get("", params=params | {"max_salary_usd": 11999})).json()["total"] == 0
    assert (await client.get("", params={"sort_by": "salary_usd", "direction": "desc"})).json()[
        "total"
    ] == 4
    for query in [
        "page=0",
        "page_size=101",
        "min_salary_usd=5&max_salary_usd=1",
        "sort_by=unknown",
    ]:
        assert (await client.get("?" + query)).status_code == 422


async def test_missing_rates_never_silently_omit_employees(client, engine):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM exchange_rates"))
    assert (await client.get("?min_salary_usd=1")).status_code == 503
    assert (await client.get("1")).status_code == 503
