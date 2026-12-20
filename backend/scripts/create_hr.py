"""Provision a login without placing a password in shell history."""

from getpass import getpass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.db import get_engine
from app.models import HRUser


def main():
    email = input("HR email: ").strip().lower()
    if (
        email.count("@") != 1
        or not all(email.split("@"))
        or " " in email
        or email == "seed@example.invalid"
    ):
        raise SystemExit("Enter a valid HR email.")
    password = getpass("Password (at least 15 characters): ")
    if len(password) < 15 or password != getpass("Confirm password: "):
        raise SystemExit("Password too short or confirmation does not match.")
    with Session(get_engine()) as db:
        if db.scalar(select(HRUser).where(HRUser.email == email)):
            raise SystemExit("Account already exists. No changes made.")
        db.add(HRUser(email=email, password_hash=hash_password(password)))
        db.commit()
    print("HR account created.")


if __name__ == "__main__":
    main()
