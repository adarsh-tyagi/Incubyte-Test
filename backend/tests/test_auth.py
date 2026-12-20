import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.main import app
from app.models import Base, HRUser

pytestmark = pytest.mark.anyio
LOGIN = {"email": "hr@example.org", "password": "example test password"}


@pytest.fixture(scope="module")
def password_hash():
    from app.auth import hash_password

    return hash_password(LOGIN["password"])


@pytest.fixture
async def client(monkeypatch, password_hash):
    from app.db import get_session

    monkeypatch.setenv("JWT_SECRET", "a" * 64)
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(HRUser(email=LOGIN["email"], password_hash=password_hash))
        db.add(HRUser(email="seed@example.invalid"))
        db.commit()

    def session():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_session] = session
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test/api/v1/auth/"
        ) as http:
            yield http
    finally:
        app.dependency_overrides.pop(get_session)
        engine.dispose()


async def test_login_identity_and_logout(client):
    response = await client.post("login", json={**LOGIN, "email": " HR@example.org "})
    assert response.status_code == 200
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert (await client.get("me", headers=headers)).json() == {"id": 1, "email": LOGIN["email"]}
    assert (await client.post("logout", headers=headers)).status_code == 204
    assert (await client.get("me", headers=headers)).status_code == 401


@pytest.mark.parametrize(
    "change",
    [{"password": "wrong"}, {"email": "missing@example.org"}, {"email": "seed@example.invalid"}],
)
async def test_invalid_credentials(client, change):
    result = await client.post("login", json={**LOGIN, **change})
    assert result.status_code == 401
    assert result.json() == {"detail": "Invalid credentials"}


async def test_missing_invalid_and_expired(client, monkeypatch):
    assert (await client.get("me")).status_code == 401
    assert (await client.get("me", headers={"Authorization": "Bearer invalid"})).status_code == 401
    monkeypatch.setattr("app.auth.TOKEN_SECONDS", -60)
    token = (await client.post("login", json=LOGIN)).json()["access_token"]
    assert (await client.get("me", headers={"Authorization": f"Bearer {token}"})).status_code == 401
