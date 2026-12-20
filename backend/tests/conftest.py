import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.auth import active_session
from app.db import get_session
from app.main import app
from app.models import Base, HRSession, HRUser
from scripts.seed import seed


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
