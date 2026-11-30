from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from expense_processor_db.models import RefreshToken, User
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import settings
from .error import EmailAlreadyRegisteredError
from .models import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
)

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


def _create_token(user_id: UUID, token_type: str, ttl_seconds: int) -> str:
    issued_at = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user_id),
        "typ": token_type,
        "iat": issued_at,
        "exp": issued_at + ttl_seconds,
        "jti": str(secrets.token_urlsafe(16)),
    }
    encoded_header = _base64url(json.dumps(header, separators=(",", ":")).encode())
    encoded_payload = _base64url(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{encoded_header}.{encoded_payload}"
    signature = hmac.new(
        settings.jwt_secret.encode(), signing_input.encode(), hashlib.sha256
    ).digest()
    return f"{signing_input}.{_base64url(signature)}"


def create_access_token(user_id: UUID) -> str:
    return _create_token(user_id, "access", settings.jwt_access_token_ttl_seconds)


def create_refresh_token(user_id: UUID) -> str:
    return secrets.token_urlsafe(48)


def _store_refresh_token(
    session: Session, user_id: UUID, token: str, family_id: UUID | None = None
) -> None:
    session.add(
        RefreshToken(
            user_id=user_id,
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            family_id=family_id or uuid4(),
            expires_at=datetime.now(UTC)
            + timedelta(seconds=settings.jwt_refresh_token_ttl_seconds),
        )
    )


def _verify_token(token: str, expected_type: str) -> UUID | None:
    try:
        encoded_header, encoded_payload, encoded_signature = token.split(".")
        signing_input = f"{encoded_header}.{encoded_payload}"
        expected_signature = hmac.new(
            settings.jwt_secret.encode(), signing_input.encode(), hashlib.sha256
        ).digest()
        signature = _decode_base64url(encoded_signature)
        if not hmac.compare_digest(signature, expected_signature):
            return None

        header = json.loads(_decode_base64url(encoded_header))
        payload = json.loads(_decode_base64url(encoded_payload))
        if not isinstance(header, dict) or header.get("alg") != "HS256":
            return None
        if not isinstance(payload, dict):
            return None
        expires_at = payload.get("exp")
        subject = payload.get("sub")
        if (
            not isinstance(expires_at, int)
            or isinstance(expires_at, bool)
            or expires_at <= int(time.time())
            or not isinstance(subject, str)
            or payload.get("typ") != expected_type
        ):
            return None
        return UUID(subject)
    except (ValueError, TypeError, json.JSONDecodeError):
        return None


def verify_access_token(token: str) -> UUID | None:
    return _verify_token(token, "access")


def refresh_user_tokens(request: RefreshRequest) -> TokenResponse | None:
    token_hash = hashlib.sha256(request.refresh_token.encode()).hexdigest()
    with Session(settings.engine) as session:
        stored_token = session.scalar(
            select(RefreshToken)
            .where(RefreshToken.token_hash == token_hash)
            .with_for_update()
        )
        if stored_token is None:
            return None
        if stored_token.revoked_at is not None:
            session.execute(
                update(RefreshToken)
                .where(RefreshToken.family_id == stored_token.family_id)
                .values(revoked_at=datetime.now(UTC))
            )
            session.commit()
            return None
        if stored_token.expires_at <= datetime.now(UTC):
            return None

        user = session.scalar(select(User).where(User.id == stored_token.user_id))
        if user is None:
            return None

        now = datetime.now(UTC)
        stored_token.revoked_at = now
        refresh_token = create_refresh_token(user.id)
        _store_refresh_token(session, user.id, refresh_token, stored_token.family_id)
        response = TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=refresh_token,
            token_type="bearer",
        )
        session.commit()
        return response


def _base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode().rstrip("=")


def _decode_base64url(value: str) -> bytes:
    return base64.b64decode(
        value + "=" * (-len(value) % 4), altchars=b"-_", validate=True
    )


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
            refresh_token = create_refresh_token(user.id)
            _store_refresh_token(session, user.id, refresh_token)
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
            refresh_token=refresh_token,
            token_type="bearer",
        )


def login_user(request: LoginRequest) -> TokenResponse | None:
    with Session(settings.engine) as session:
        user = session.scalar(select(User).where(User.email == request.email))
        if user is None or not verify_password(request.password, user.password_hash):
            return None

        refresh_token = create_refresh_token(user.id)
        _store_refresh_token(session, user.id, refresh_token)
        session.commit()
        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=refresh_token,
            token_type="bearer",
        )
