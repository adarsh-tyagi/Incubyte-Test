import csv
from io import StringIO

import pytest
from sqlalchemy import text

from app.auth import active_session
from app.main import app

pytestmark = pytest.mark.anyio
REPORT = "http://test/api/v1/analytics/dashboard"


@pytest.fixture
async def team(client):
    for n, (currency, amount) in enumerate([("INR", 1000000), ("USD", 18000), ("USD", 25000)]):
        result = await client.post(
            "",
            json={
                "code": f"REPORT{n}",
                "name": ["=formula", "Lee, Pat", "Morgan"][n],
                "email": f"pay{n}@example.org",
                "country": "India" if n == 0 else "USA",
                "department": "Sample",
                "job_title": "Engineer",
                "level": "Senior" if n < 2 else "Lead",
                "currency": currency,
                "annual_salary": amount,
                "joining_date": "2024-01-01",
            },
        )
        assert result.status_code == 201
    return result.json()


async def test_mixed_currency_and_medians(client, team):
    response = await client.get(REPORT, params={"department": "Sample", "level": "Senior"})
    assert response.status_code == 200
    data = response.json()
    assert data["currency"] == "USD" and data["rate_date"] == "2026-01-01"
    assert data["summary"] == {
        "headcount": 2,
        "country_count": 2,
        "payroll": "30000.00",
        "mean": "15000.00",
        "median": "15000.00",
        "minimum": "12000.00",
        "maximum": "18000.00",
    }
    for key in ["by_country", "by_department", "by_job_title", "by_level"]:
        assert sum(g["headcount"] for g in data[key]) == 2
    full = (await client.get(REPORT, params={"department": "Sample"})).json()
    assert full["summary"]["median"] == "18000.00"
    assert [b["headcount"] for b in full["bands"]][:2] == [2, 1]


async def test_current_active_pay_only(client, team):
    path = str(team["id"])
    revision = await client.post(
        path + "/salaries",
        json={
            "expected_salary_id": team["current_salary_id"],
            "annual_salary": 30000,
            "reason": "Review",
            "effective_date": "2025-01-01",
        },
    )
    assert revision.status_code == 201
    query = {"department": "Sample", "country": "USA", "job_title": "Engineer"}
    assert (await client.get(REPORT, params=query)).json()["summary"]["payroll"] == "48000.00"
    await client.patch(path + "/status", json={"is_active": False})
    assert (await client.get(REPORT, params=query)).json()["summary"]["payroll"] == "18000.00"


async def test_empty(client):
    data = (await client.get(REPORT, params={"country": "Unknown"})).json()
    assert data["summary"]["payroll"] == "0.00"
    assert data["summary"]["median"] is None
    assert data["by_country"] == []
    assert sum(b["headcount"] for b in data["bands"]) == 0


async def test_csv_matches_filters_without_paging(client, team):
    result = await client.get(
        "export?department=Sample&page_size=1&page=2&sort_by=salary_usd&max_salary_usd=18000"
    )
    assert result.status_code == 200
    assert "attachment" in result.headers["content-disposition"]
    rows = list(csv.DictReader(StringIO(result.text.lstrip("\ufeff"))))
    assert [r["name"] for r in rows] == ["'=formula", "Lee, Pat"]
    assert rows[0]["currency"] == "INR" and rows[0]["salary_usd"] == "12000.00"


@pytest.mark.parametrize("path", [REPORT, "export"])
async def test_missing_rate(client, engine, path):
    with engine.begin() as db:
        db.execute(text("DELETE FROM exchange_rates"))
    assert (await client.get(path)).status_code == 503


@pytest.mark.parametrize("path", [REPORT, "export"])
async def test_reports_require_auth(client, path):
    del app.dependency_overrides[active_session]
    assert (await client.get(path)).status_code == 401


async def test_export_preserves_fractional_cents(client, team):
    original = (await client.get("?search=REPORT0")).json()["items"][0]
    changed = await client.post(
        str(original["id"]) + "/salaries",
        json={
            "annual_salary": "1000001",
            "expected_salary_id": original["current_salary_id"],
            "effective_date": "2025-01-01",
            "reason": "Review",
        },
    )
    assert changed.status_code == 201
    result = await client.get("export?search=REPORT0")
    row = next(csv.DictReader(StringIO(result.text.lstrip("\ufeff"))))
    assert row["salary_usd"].rstrip("0") == "12000.012"
