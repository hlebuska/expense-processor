from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from uuid import UUID

from expense_processor_db.models import User
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import settings
from .error import EmailAlreadyRegisteredError
from .models import LoginRequest, RegisterRequest, RegisterResponse, TokenResponse

PASSWORD_HASH_ITERATIONS = 600_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt, PASSWORD_HASH_ITERATIONS
    )
    encoded_salt = base64.urlsafe_b64encode(salt).decode().rstrip("=")
    encoded_digest = base64.urlsafe_b64encode(digest).decode().rstrip("=")
    return f"pbkdf2_sha256${PASSWORD_HASH_ITERATIONS}${encoded_salt}${encoded_digest}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations_text, encoded_salt, encoded_digest = password_hash.split(
            "$"
        )
        iterations = int(iterations_text)
        if algorithm != "pbkdf2_sha256" or not 100_000 <= iterations <= 2_000_000:
            return False
        salt = base64.urlsafe_b64decode(encoded_salt + "=" * (-len(encoded_salt) % 4))
        expected_digest = base64.urlsafe_b64decode(
            encoded_digest + "=" * (-len(encoded_digest) % 4)
        )
    except (ValueError, TypeError):
        return False

    actual_digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return hmac.compare_digest(actual_digest, expected_digest)


def create_access_token(user_id: UUID) -> str:
    issued_at = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user_id),
        "iat": issued_at,
        "exp": issued_at + settings.jwt_access_token_ttl_seconds,
        "jti": str(secrets.token_urlsafe(16)),
    }
    encoded_header = _base64url(json.dumps(header, separators=(",", ":")).encode())
    encoded_payload = _base64url(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{encoded_header}.{encoded_payload}"
    signature = hmac.new(
        settings.jwt_secret.encode(), signing_input.encode(), hashlib.sha256
    ).digest()
    return f"{signing_input}.{_base64url(signature)}"


def _base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode().rstrip("=")


def register_user(request: RegisterRequest) -> RegisterResponse:
    with Session(settings.engine) as session:
        existing_user = session.scalar(
            select(User.id).where(User.email == request.email)
        )
        if existing_user is not None:
            raise EmailAlreadyRegisteredError

        user = User(
            email=request.email,
            password_hash=hash_password(request.password),
            email_verified=False,
            base_currency=request.base_currency,
        )
        session.add(user)
        try:
            session.flush()
            access_token = create_access_token(user.id)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise EmailAlreadyRegisteredError from exc
        session.refresh(user)
        return RegisterResponse(
            id=user.id,
            email=user.email,
            base_currency=user.base_currency,
            access_token=access_token,
            token_type="bearer",
        )


def login_user(request: LoginRequest) -> TokenResponse | None:
    with Session(settings.engine) as session:
        user = session.scalar(select(User).where(User.email == request.email))
        if user is None or not verify_password(request.password, user.password_hash):
            return None

        return TokenResponse(
            access_token=create_access_token(user.id),
            token_type="bearer",
        )
