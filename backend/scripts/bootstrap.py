"""Initialize a dedicated synthetic demo database before serving requests."""

import os

from alembic import command
from alembic.config import Config
from sqlalchemy import insert, select, text
from sqlalchemy.engine import Connection

from app.auth import hash_password
from app.db import get_engine
from app.models import HRUser
from scripts.seed import seed


def prepare_demo(conn: Connection, email: str, password: str) -> None:
    email = email.strip().lower()
    if (
        email.count("@") != 1
        or not all(email.split("@"))
        or " " in email
        or email == "seed@example.invalid"
        or len(password) < 15
    ):
        raise ValueError("Supply a valid reviewer email and a password of at least 15 characters")
    seed(conn)
    if conn.scalar(select(HRUser.id).where(HRUser.email == email)) is None:
        conn.execute(insert(HRUser).values(email=email, password_hash=hash_password(password)))


def main():
    if not os.environ.get("DATABASE_URL") or len(os.environ.get("JWT_SECRET", "")) < 32:
        raise SystemExit("Set DATABASE_URL and a JWT_SECRET of at least 32 characters")
    with get_engine().begin() as conn:
        # Serialize overlapping deploys, including migration and initial seed.
        conn.execute(text("SELECT pg_advisory_xact_lock(31865071)"))
        config = Config("alembic.ini")
        config.attributes["connection"] = conn
        command.upgrade(config, "head")
        if os.getenv("DEMO_BOOTSTRAP") == "true":
            prepare_demo(conn, os.environ["DEMO_EMAIL"], os.environ["DEMO_PASSWORD"])


if __name__ == "__main__":
    main()
