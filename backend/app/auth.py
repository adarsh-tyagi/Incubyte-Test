from datetime import UTC, datetime, timedelta
from hashlib import scrypt
from secrets import compare_digest, token_bytes, token_hex
from threading import BoundedSemaphore
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, SecretStr
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import Settings, get_session
from app.models import HRSession, HRUser

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
DB = Annotated[Session, Depends(get_session)]
TOKEN_SECONDS = 1800
# Bound concurrent memory use per worker during password verification.
_hash_slots = BoundedSemaphore(2)


class Credentials(BaseModel):
    email: str
    password: SecretStr


class AccessToken(BaseModel):
    access_token: str
    expires_in: int
    token_type: str = "bearer"


class Identity(BaseModel):
    id: int
    email: str


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or token_bytes(16)
    with _hash_slots:
        digest = scrypt(password.encode(), salt=salt, n=2**17, r=8, p=1, maxmem=256 * 1024**2)
    return f"scrypt-v1${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str | None) -> bool:
    if not stored:
        hash_password(password)
        return False
    try:
        version, salt, _ = stored.split("$")
        return version == "scrypt-v1" and compare_digest(
            hash_password(password, bytes.fromhex(salt)), stored
        )
    except ValueError:
        return False


def signing_key() -> str:
    secret = Settings().jwt_secret
    if not secret or len(secret.get_secret_value()) < 32:
        raise HTTPException(503, "Authentication is not configured")
    return secret.get_secret_value()


@router.post("/login")
def login(credentials: Credentials, response: Response, db: DB) -> AccessToken:
    key = signing_key()
    email = credentials.email.strip().lower()
    user = db.scalar(select(HRUser).where(HRUser.email == email))
    if not verify_password(
        credentials.password.get_secret_value(), user.password_hash if user else None
    ):
        raise HTTPException(401, "Invalid credentials")
    now = datetime.now(UTC)
    expiry = now + timedelta(seconds=TOKEN_SECONDS)
    session_id = token_hex(16)
    token = jwt.encode(
        {"sub": str(user.id), "jti": session_id, "iat": now, "exp": expiry}, key, algorithm="HS256"
    )
    db.execute(delete(HRSession).where(HRSession.expires_at <= now))
    db.add(HRSession(id=session_id, user_id=user.id, expires_at=expiry))
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return AccessToken(access_token=token, expires_in=TOKEN_SECONDS)


def active_session(
    db: DB,
    auth: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))],
) -> HRSession:
    unauthorized = HTTPException(
        401, "Invalid or expired session", headers={"WWW-Authenticate": "Bearer"}
    )
    if not auth:
        raise unauthorized
    try:
        claims = jwt.decode(
            auth.credentials,
            signing_key(),
            algorithms=["HS256"],
            options={"require": ["sub", "jti", "exp", "iat"]},
        )
    except jwt.InvalidTokenError as exc:
        raise unauthorized from exc
    session = db.scalar(
        select(HRSession).where(
            HRSession.id == claims["jti"], HRSession.expires_at > datetime.now(UTC)
        )
    )
    if not session or str(session.user_id) != claims["sub"]:
        raise unauthorized
    return session


@router.get("/me")
def current_user(db: DB, session: Annotated[HRSession, Depends(active_session)]) -> Identity:
    user = db.get(HRUser, session.user_id)
    return Identity(id=user.id, email=user.email)


@router.post("/logout", status_code=204)
def logout(db: DB, session: Annotated[HRSession, Depends(active_session)]) -> None:
    db.delete(session)
    db.commit()
