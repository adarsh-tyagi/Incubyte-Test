from functools import cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    postgres_password: SecretStr | None = None
    jwt_secret: SecretStr | None = None
    database_url: SecretStr | None = None
    test_database_url: SecretStr | None = None
    run_local_postgres_tests: bool = False

    def local_url(self) -> URL:
        if not self.postgres_password:
            raise ValueError("Set POSTGRES_PASSWORD in the project root .env file")
        return URL.create(
            "postgresql+psycopg",
            username="payscope",
            password=self.postgres_password.get_secret_value(),
            host="127.0.0.1",
            port=5432,
            database="payscope",
        )


def database_url() -> URL:
    settings = Settings()
    if settings.database_url:
        url = make_url(settings.database_url.get_secret_value())
        if url.drivername in {"postgres", "postgresql"}:
            return url.set(drivername="postgresql+psycopg")
        return url
    return settings.local_url()


@cache
def get_engine():
    return create_engine(database_url(), pool_pre_ping=True)


def get_session():
    with Session(get_engine()) as db:
        yield db
