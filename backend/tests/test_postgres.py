from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, func, inspect, select
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from app.db import Settings
from app.employee_schemas import DirectoryQuery
from app.employees import directory
from app.models import Base, Employee, Salary
from app.reporting import ReportFilters, dashboard, export_employees
from app.salaries import Revision, revise
from scripts.seed import seed


@pytest.fixture
def postgres_url():
    settings = Settings()
    if settings.test_database_url:
        url = settings.test_database_url.get_secret_value()
    elif settings.run_local_postgres_tests:
        url = settings.local_url()
    else:
        pytest.skip("Set RUN_LOCAL_POSTGRES_TESTS=true or TEST_DATABASE_URL")

    return url


def test_migrate_seed_and_downgrade(postgres_url):
    from alembic import command
    from alembic.config import Config

    engine = create_engine(postgres_url)
    schema = f"test_{uuid4().hex}"
    with engine.connect() as connection:
        # Closing the connection rolls back the outer transaction, including the schema.
        connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
        connection.exec_driver_sql(f"SET LOCAL search_path TO {schema}")
        config = Config("alembic.ini")
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        assert seed(connection)
        assert not seed(connection)
        assert connection.scalar(select(func.count()).select_from(Employee)) == 10_000
        assert connection.scalar(select(func.count()).select_from(Salary)) == 15_000
        with Session(connection) as db:
            page = directory(db, DirectoryQuery(is_active=True, sort_by="salary_usd"))
            assert page.total == 9500
            assert len(page.items) == 25
            amounts = [item.salary_usd for item in page.items]
            assert amounts == sorted(amounts)
            report = dashboard(db, ReportFilters())
            assert report.summary.headcount == 9500
            assert sum(b.headcount for b in report.bands) == 9500
            export = export_employees(db, DirectoryQuery(page_size=1))
            assert len(export.body.splitlines()) == 10001
        command.downgrade(config, "base")
        assert inspect(connection).get_table_names(schema=schema) == ["alembic_version"]
    engine.dispose()


def test_concurrent_salary_revisions(postgres_url):
    # Two independent connections must see the same committed fixture.
    schema = f"salary_test_{uuid4().hex}"
    engine = create_engine(postgres_url, execution_options={"schema_translate_map": {None: schema}})
    with engine.begin() as conn:
        conn.execute(CreateSchema(schema))
        Base.metadata.create_all(conn)
        seed(conn, count=1)
        original = conn.scalar(select(Salary.id))

    start = Barrier(2, timeout=10)

    def submit(amount):
        data = Revision(
            expected_salary_id=original,
            annual_salary=amount,
            reason="Review",
            effective_date=date(2026, 1, 1),
        )
        with Session(engine) as db:
            db.connection().exec_driver_sql("SET LOCAL lock_timeout = '5s'")
            start.wait()
            try:
                revise(db, 1, data, 1)
            except HTTPException as exc:
                return exc.status_code
            return 201

    try:
        with ThreadPoolExecutor(max_workers=2) as workers:
            assert sorted(workers.map(submit, [55000, 60000])) == [201, 409]
        with engine.connect() as conn:
            assert conn.scalar(select(func.count()).select_from(Salary)) == 2
    finally:
        with engine.begin() as conn:
            Base.metadata.drop_all(conn)
            conn.execute(DropSchema(schema))
        engine.dispose()
