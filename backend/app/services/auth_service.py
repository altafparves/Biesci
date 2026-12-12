from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Optional
import uuid
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlmodel import Session, select
from app.config import get_settings
from app.infrastructure.db.models import UserModel, WorkspaceModel
from app.infrastructure.db.session import get_session
from app.schemas.auth import (
    AuthTokenResponse,
    LoginRequest,
    RegisterRequest,
    UpdateUserProfileRequest,
    UserProfile,
)
from app.services.plans import normalize_plan
from app.services.workspace_service import DEMO_USER_ID, delete_workspace_service

bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="BearerAuth",
    description=(
        "JWT access token returned by `POST /api/v1/auth/login` or `POST /api/v1/auth/register`. "
        "Workspace endpoints also support unauthenticated demo-user fallback when no token is provided."
    ),
)
_REVOKED_TOKENS: set[str] = set()


def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_hex.encode("utf-8"),
        120_000,
    )
    return f"{salt_hex}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash or "$" not in stored_hash:
        return False
    salt_hex, _ = stored_hash.split("$", 1)
    candidate = hash_password(password, salt_hex)
    return secrets.compare_digest(candidate, stored_hash)


def _create_jwt(user: UserModel, token_kind: str, expires_delta: timedelta) -> str:
    settings = get_settings()
    secret = settings.supabase_jwt_secret or settings.jwt_secret_key
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.id,
        "email": user.email,
        "kind": token_kind,
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def build_auth_response(user: UserModel) -> AuthTokenResponse:
    access_token = _create_jwt(user, "access", timedelta(hours=1))
    refresh_token = _create_jwt(user, "refresh", timedelta(days=7))
    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        user=UserProfile(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            institution=user.institution,
            plan=user.plan,
            created_at=user.created_at,
        ),
    )


def decode_token(token: str) -> dict:
    if token in _REVOKED_TOKENS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
        )
    settings = get_settings()
    if settings.supabase_jwt_secret:
        secrets_to_try = [settings.supabase_jwt_secret]
        if settings.jwt_secret_key != "biesci-dev-jwt-secret-key-change-in-production":
            secrets_to_try.append(settings.jwt_secret_key)
    else:
        secrets_to_try = [settings.jwt_secret_key]
    last_err: Optional[Exception] = None
    for secret in secrets_to_try:
        try:
            return jwt.decode(
                token,
                secret,
                algorithms=["HS256"],
                options={"verify_aud": False},
            )
        except Exception as err:
            last_err = err
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=f"Invalid or expired token: {last_err}",
    )


def register_user_service(session: Session, body: RegisterRequest) -> AuthTokenResponse:
    email_norm = body.email.strip().lower()
    existing = session.exec(
        select(UserModel).where(UserModel.email == email_norm)
    ).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )
    user = UserModel(
        email=email_norm,
        password_hash=hash_password(body.password),
        full_name=body.full_name.strip() or "Student",
        institution=body.institution.strip() or "DTETI UGM",
        plan=normalize_plan(get_settings().default_signup_plan),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return build_auth_response(user)


def login_user_service(session: Session, body: LoginRequest) -> AuthTokenResponse:
    email_norm = body.email.strip().lower()
    user = session.exec(
        select(UserModel).where(UserModel.email == email_norm)
    ).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    return build_auth_response(user)


def refresh_token_service(session: Session, refresh_token: str) -> AuthTokenResponse:
    claims = decode_token(refresh_token)
    if claims.get("kind") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    user_id = claims.get("sub")
    user = session.get(UserModel, user_id) if user_id else None
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found for refresh token",
        )
    return build_auth_response(user)


def revoke_token(token: Optional[str]) -> None:
    if token:
        _REVOKED_TOKENS.add(token)


def resolve_user_from_token(session: Session, token: str) -> UserModel:
    claims = decode_token(token)
    if "kind" in claims and claims.get("kind") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token",
        )
    user_id = str(claims.get("sub") or "")
    email = str(claims.get("email") or "").strip().lower()
    user = session.get(UserModel, user_id) if user_id else None
    if user is None and email:
        user = session.exec(select(UserModel).where(UserModel.email == email)).first()
    if user is None and user_id and email:
        meta = claims.get("user_metadata") or {}
        user = UserModel(
            id=user_id,
            email=email,
            password_hash="",
            full_name=meta.get("full_name") or email.split("@")[0].title(),
            institution=meta.get("institution") or "DTETI UGM",
            plan=normalize_plan(get_settings().default_signup_plan),
        )
        session.add(user)
        session.commit()
        session.refresh(user)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user no longer exists",
        )
    return user


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    session: Session = Depends(get_session),
) -> UserModel:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization Bearer token",
        )
    return resolve_user_from_token(session, credentials.credentials)


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    session: Session = Depends(get_session),
) -> UserModel:
    if credentials is not None and credentials.credentials:
        return resolve_user_from_token(session, credentials.credentials)
    if get_settings().app_env.lower() == "production":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization Bearer token",
        )
    # Look the demo account up by id only: falling back to "any user" would expose a real account.
    demo = session.get(UserModel, DEMO_USER_ID)
    if demo is None:
        email_taken = session.exec(
            select(UserModel).where(UserModel.email == "altaface@mail.com")
        ).first()
        demo = UserModel(
            id=DEMO_USER_ID,
            email="demo@biesci.local" if email_taken else "altaface@mail.com",
            password_hash=hash_password("biesci123"),
            full_name="Altaf Ace",
            institution="DTETI UGM",
            plan="ace",
        )
        session.add(demo)
        session.commit()
        session.refresh(demo)
    return demo


def update_user_profile_service(
    session: Session, user: UserModel, body: UpdateUserProfileRequest
) -> UserProfile:
    if body.full_name is not None and body.full_name.strip():
        user.full_name = body.full_name.strip()
    if body.email is not None and body.email.strip():
        new_email = body.email.strip().lower()
        if new_email != user.email:
            clash = session.exec(
                select(UserModel).where(UserModel.email == new_email)
            ).first()
            if clash is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Email already in use",
                )
            user.email = new_email
    if body.institution is not None and body.institution.strip():
        user.institution = body.institution.strip()
    session.add(user)
    session.commit()
    session.refresh(user)
    return UserProfile(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        institution=user.institution,
        plan=user.plan,
        created_at=user.created_at,
    )


def delete_user_account_service(session: Session, user: UserModel) -> None:
    owned_workspaces = session.exec(
        select(WorkspaceModel).where(WorkspaceModel.user_id == user.id)
    ).all()
    for ws in owned_workspaces:
        delete_workspace_service(session, ws.id)
    session.delete(user)
    session.commit()
