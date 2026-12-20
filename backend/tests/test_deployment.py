import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import database_url
from app.models import Employee, HRUser
from scripts.bootstrap import prepare_demo


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_render_url_preserves_credentials_and_options(monkeypatch, scheme):
    monkeypatch.setenv("DATABASE_URL", f"{scheme}://demo:p%40ss@db:5432/demo?sslmode=require")
    url = database_url()
    assert url.drivername == "postgresql+psycopg"
    assert url.password == "p@ss"
    assert url.query["sslmode"] == "require"


def test_restart_preserves_existing_data(engine):
    with engine.begin() as conn:
        prepare_demo(conn, "hr@acme.example", "a temporary example password")
        prepare_demo(conn, "hr@acme.example", "a temporary example password")
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Employee)) == 2
        accounts = db.scalars(select(HRUser).where(HRUser.email == "hr@acme.example")).all()
        assert len(accounts) == 1
        assert accounts[0].password_hash.startswith("scrypt-v1$")


def test_seed_account_stays_disabled(engine):
    with engine.begin() as conn, pytest.raises(ValueError):
        prepare_demo(conn, "seed@example.invalid", "a temporary example password")
