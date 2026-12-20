import pytest

from app.auth import active_session
from app.main import app

pytestmark = pytest.mark.anyio


@pytest.fixture
async def revision(client):
    response = await client.post(
        "",
        json={
            "code": "PAY01",
            "email": "pay@example.org",
            "name": "Sam",
            "country": "India",
            "department": "Engineering",
            "job_title": "Developer",
            "level": "Senior",
            "joining_date": "2024-01-01",
            "currency": "INR",
            "annual_salary": "50000.00",
        },
    )
    employee = response.json()
    return f"{employee['id']}/salaries", {
        "expected_salary_id": employee["current_salary_id"],
        "annual_salary": "55000.00",
        "effective_date": "2025-01-01",
        "reason": "Annual review",
    }


async def test_raise_then_reduction(client, revision):
    path, data = revision
    result = await client.post(path, json=data)
    assert result.status_code == 201
    assert result.json()["increment_percent"] == "10.00"
    assert result.json()["changed_by"] == 3
    assert result.json()["currency"] == "INR"
    page = (await client.get("?search=PAY01")).json()
    assert page["total"] == 1
    assert page["items"][0]["annual_salary"] == "55000.00"
    assert page["items"][0]["current_salary_id"] == result.json()["id"]
    cut = data | {
        "expected_salary_id": result.json()["id"],
        "effective_date": "2025-02-01",
        "annual_salary": "50000.00",
        "reason": "Correction",
    }
    assert (await client.post(path, json=cut)).status_code == 201
    history = (await client.get(path)).json()
    assert [item["increment_percent"] for item in history] == ["-9.09", "10.00", None]
    assert history[0]["previous_salary"] == "55000.00"
    assert history[1]["reason"] == "Annual review"
    assert history[2]["previous_salary"] is None


async def test_stale_revision(client, revision):
    path, data = revision
    assert (await client.post(path, json=data)).status_code == 201
    assert (
        await client.post(path, json=data | {"effective_date": "2025-03-01"})
    ).status_code == 409
    assert len((await client.get(path)).json()) == 2


@pytest.mark.parametrize(
    "change",
    [
        {"annual_salary": 0},
        {"annual_salary": -1},
        {"annual_salary": "100.001"},
        {"reason": " "},
        {"effective_date": "2999-01-01"},
        {"effective_date": "2024-01-01"},
        {"effective_date": "2023-12-01"},
        {"currency": "USD"},
        {"changed_by": 42},
    ],
)
async def test_invalid_revision_preserves_history(client, revision, change):
    path, data = revision
    assert (await client.post(path, json=data | change)).status_code == 422
    assert len((await client.get(path)).json()) == 1


async def test_inactive_and_missing(client, revision):
    path, data = revision
    await client.patch(path.replace("salaries", "status"), json={"is_active": False})
    assert (await client.post(path, json=data)).status_code == 409
    assert len((await client.get(path)).json()) == 1
    assert (await client.get("999/salaries")).status_code == 404
    assert (await client.post("999/salaries", json=data)).status_code == 404


async def test_requires_hr(client):
    del app.dependency_overrides[active_session]
    assert (await client.get("1/salaries")).status_code == 401
    assert (await client.post("1/salaries", json={})).status_code == 401
