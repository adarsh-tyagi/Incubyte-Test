from uuid import uuid4

import pytest
from sqlalchemy import create_engine, func, inspect, select

from app.db import Settings
from app.models import Employee, Salary
from scripts.seed import seed


def test_migrate_seed_and_downgrade():
    settings = Settings()
    if settings.test_database_url:
        url = settings.test_database_url.get_secret_value()
    elif settings.run_local_postgres_tests:
        url = settings.local_url()
    else:
        pytest.skip("Set RUN_LOCAL_POSTGRES_TESTS=true or TEST_DATABASE_URL")

    from alembic import command
    from alembic.config import Config

    engine = create_engine(url)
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
        command.downgrade(config, "base")
        assert inspect(connection).get_table_names(schema=schema) == ["alembic_version"]
    engine.dispose()
