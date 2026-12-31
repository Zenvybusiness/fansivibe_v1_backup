"""Auth API router — D-AUTH-1 real authentication (M1, endpoints #02–05).

`POST /v1/auth/register` (O-1/UC-1), `POST /v1/auth/login` (O-3/UC-3),
`POST /v1/auth/logout` (O-4/UC-4), `POST /v1/auth/social` (O-2/UC-2)
per `docs/api/AUTH_API.md` §5. Account deletion (O-6) lives at
`DELETE /v1/users/me` (`routers/users.py`, TRX-8 cascade); no refresh
endpoint exists (§3.1 — explicitly excluded, never invented).

- Register/login are public (credentials in, session out); logout is
  auth (the session in the Bearer header is revoked, 204).
- Register requires the contract's `Idempotency-Key` (C-12/API-33):
  same key + same payload replays to the same account, never a
  duplicate; a taken email under a fresh key is a 409.
- Social validates the frozen shape (provider allow-list, non-empty
  provider token) then answers the honest 502: no external identity
  provider is configured in this instantiation, so no session is ever
  minted from an unverified provider token.
- Error bodies are the frozen `{error:{code,message,details}}`
  taxonomy; login failures are a uniform 401 (enumeration control).
- Nothing here logs credentials, emails-as-secrets, or tokens (ER-4).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import hashlib
import logging
import secrets
import smtplib
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Header
from fastapi.responses import Response
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.api.errors import (
    ApiError,
    authentication_error,
    external_failure,
    validation,
)
from app.api.routers.users import build_profile_view
from app.api.schemas.auth import (
    AuthResponse,
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RegisterRequest,
    SocialSignInRequest,
)
from app.application.auth import RegisterAccount, SignIn, SignOut, normalize_email, resolve_session, validated_register_password
from app.application.users import GetProfile
from app.api.rate_limit import auth_rate_limit
from app.config.settings import get_settings
from app.infrastructure.db.repositories import (
    AuthRepositorySQL,
    UserStateRepositorySQL,
)
from app.infrastructure.db.models import PasswordResetToken, UserSession, Users
from app.infrastructure.auth import hash_password
from app.infrastructure.db.session import get_db

router = APIRouter(prefix="/v1/auth", tags=["auth"])

_SOCIAL_PROVIDERS = ("google", "apple")
_logger = logging.getLogger("fansivibe.api.password_reset")


def _send_reset_email(settings, email: str, token: str) -> None:
    message = EmailMessage()
    message["Subject"] = "Reset your Fansivibe password"
    message["From"] = settings.password_reset_from_email
    message["To"] = email
    url = f"{settings.password_reset_url}?{urlencode({'token': token})}"
    message.set_content(f"Use this link to reset your Fansivibe password. It expires in 30 minutes and can be used once.\n\n{url}\n\nIf you did not request this, you can ignore this email.")
    if settings.password_reset_smtp_port == 465:
        with smtplib.SMTP_SSL(settings.password_reset_smtp_host, 465, timeout=10) as smtp:
            if settings.password_reset_smtp_user:
                smtp.login(settings.password_reset_smtp_user, settings.password_reset_smtp_password or "")
            smtp.send_message(message)
    else:
        with smtplib.SMTP(settings.password_reset_smtp_host, settings.password_reset_smtp_port, timeout=10) as smtp:
            smtp.starttls()
            if settings.password_reset_smtp_user:
                smtp.login(settings.password_reset_smtp_user, settings.password_reset_smtp_password or "")
            smtp.send_message(message)


def _auth_response(
    db: Session,
    *,
    user_id,
    access_token: str,
) -> AuthResponse:
    settings = get_settings()
    record = GetProfile(user_state=UserStateRepositorySQL(db))(user_id=user_id)
    return AuthResponse(
        accessToken=access_token,
        tokenType="bearer",
        expiresIn=settings.auth_expires_in_s,
        profile=build_profile_view(db, record),
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=201,
    responses={
        409: {"model": dict},
        422: {"model": dict},
        429: {"model": dict},
    },
)
def register_account(
    request: RegisterRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    _: None = Depends(auth_rate_limit),
) -> AuthResponse:
    """Create an account + first session (UC-1, 201 `AuthResponse`)."""
    if not idempotency_key:
        raise validation(
            [{"field": "Idempotency-Key", "error": "required header"}]
        )
    settings = get_settings()
    use_case = RegisterAccount(auth=AuthRepositorySQL(db))
    account, token = use_case(
        email=request.email,
        password=request.password,
        display_name=request.displayName,
        idempotency_key=idempotency_key,
        secret=settings.auth_secret,
        expires_in_s=settings.auth_expires_in_s,
    )
    return _auth_response(db, user_id=account.user_id, access_token=token)


@router.post(
    "/login",
    response_model=AuthResponse,
    responses={
        401: {"model": dict},
        422: {"model": dict},
        429: {"model": dict},
    },
)
def sign_in(
    request: LoginRequest,
    db: Session = Depends(get_db),
    _: None = Depends(auth_rate_limit),
) -> AuthResponse:
    """Verify credentials and issue one session (UC-3, 200 `AuthResponse`)."""
    settings = get_settings()
    use_case = SignIn(auth=AuthRepositorySQL(db))
    account, token = use_case(
        email=request.email,
        password=request.password,
        secret=settings.auth_secret,
        expires_in_s=settings.auth_expires_in_s,
    )
    return _auth_response(db, user_id=account.user_id, access_token=token)


@router.post("/password-reset/request", status_code=202, responses={429: {"model": dict}})
def request_password_reset(
    request: PasswordResetRequest,
    db: Session = Depends(get_db),
    _: None = Depends(auth_rate_limit),
) -> dict[str, str]:
    settings = get_settings()
    if not settings.password_reset_smtp_host or not settings.password_reset_from_email:
        raise external_failure()
    email = normalize_email(request.email)
    account = db.execute(
        select(Users).where(Users.auth_provider == "email", Users.auth_subject == email)
    ).scalar_one_or_none()
    if account is not None and account.password_hash is not None:
        token = secrets.token_urlsafe(32)
        digest = hashlib.sha256(token.encode()).hexdigest()
        db.execute(delete(PasswordResetToken).where(
            PasswordResetToken.user_id == account.id,
            PasswordResetToken.expires_at <= datetime.now(timezone.utc),
        ))
        db.add(PasswordResetToken(
            user_id=account.id,
            token_digest=digest,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        ))
        db.commit()
        try:
            _send_reset_email(settings, email, token)
        except Exception:
            db.execute(delete(PasswordResetToken).where(
                PasswordResetToken.user_id == account.id,
                PasswordResetToken.token_digest == digest,
            ))
            db.commit()
            _logger.warning("Password reset email delivery failed")
    return {"message": "If an account exists for that email, password reset instructions have been sent."}


@router.post("/password-reset/confirm", status_code=204, responses={400: {"model": dict}})
def confirm_password_reset(
    request: PasswordResetConfirmRequest,
    db: Session = Depends(get_db),
    _: None = Depends(auth_rate_limit),
):
    validated_register_password(request.newPassword)
    digest = hashlib.sha256(request.token.encode()).hexdigest()
    now = datetime.now(timezone.utc)
    reset = db.execute(
        select(PasswordResetToken)
        .where(PasswordResetToken.token_digest == digest)
        .with_for_update()
    ).scalar_one_or_none()
    if reset is None or reset.used_at is not None or reset.expires_at <= now:
        raise ApiError(status_code=400, code="VALIDATION_ERROR", message="This reset link is invalid or expired.")
    db.execute(update(Users).where(Users.id == reset.user_id).values(password_hash=hash_password(request.newPassword)))
    db.execute(update(PasswordResetToken).where(
        PasswordResetToken.user_id == reset.user_id,
        PasswordResetToken.used_at.is_(None),
    ).values(used_at=now))
    db.execute(update(UserSession).where(
        UserSession.user_id == reset.user_id,
        UserSession.revoked_at.is_(None),
    ).values(revoked_at=now))
    db.commit()
    return Response(status_code=204)


@router.post(
    "/logout",
    status_code=204,
    responses={401: {"model": dict}},
)
def sign_out(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Revoke the caller's session (UC-4, 204).

    A missing/unresolvable token is a 401 (AUTH_API §5.4 — the client
    treats its local logout as complete regardless, which is the
    idempotency the contract means).
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise authentication_error()
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise authentication_error()
    settings = get_settings()
    auth = AuthRepositorySQL(db)
    _, session_id = resolve_session(
        auth, token=token, secret=settings.auth_secret
    )
    SignOut(auth=auth)(session_id=session_id)
    return Response(status_code=204)


@router.post(
    "/social",
    responses={
        422: {"model": dict},
        502: {"model": dict},
    },
)
def social_sign_in(
    request: SocialSignInRequest,
    db: Session = Depends(get_db),
):
    """Exchange a provider token (O-2/UC-2) — honestly unavailable.

    The frozen shape is validated (provider allow-list 422 with allowed
    values; non-empty provider token 422); verification itself needs an
    external identity provider that is not configured in this
    instantiation, so the exchange answers 502
    `EXTERNAL_SERVICE_FAILURE` (AUTH_API §5.2) and mints nothing.
    Accepting an unverified provider token would be a production auth
    bypass — never done.
    """
    if request.provider not in _SOCIAL_PROVIDERS:
        raise ApiError(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Some of the provided values are not valid. Please check your input.",
            details={
                "field_errors": [
                    {
                        "field": "provider",
                        "error": "unsupported provider",
                        "allowed": list(_SOCIAL_PROVIDERS),
                    }
                ]
            },
        )
    if not isinstance(request.providerToken, str) or not request.providerToken.strip():
        raise validation([{"field": "providerToken", "error": "required"}])
    raise external_failure()
