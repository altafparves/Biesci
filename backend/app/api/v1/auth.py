from typing import Optional
from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlmodel import Session
from app.infrastructure.db.models import UserModel
from app.infrastructure.db.session import get_session
from app.schemas.auth import (
    AuthTokenResponse,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    UserProfile,
)
from app.services.auth_service import (
    bearer_scheme,
    get_current_user,
    login_user_service,
    refresh_token_service,
    register_user_service,
    revoke_token,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    body: RegisterRequest,
    session: Session = Depends(get_session),
) -> AuthTokenResponse:
    return register_user_service(session, body)


@router.post("/login", response_model=AuthTokenResponse)
def login(
    body: LoginRequest,
    session: Session = Depends(get_session),
) -> AuthTokenResponse:
    return login_user_service(session, body)


@router.post("/refresh", response_model=AuthTokenResponse)
def refresh(
    body: RefreshTokenRequest,
    session: Session = Depends(get_session),
) -> AuthTokenResponse:
    return refresh_token_service(session, body.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> None:
    if credentials is not None:
        revoke_token(credentials.credentials)


@router.get("/me", response_model=UserProfile)
def get_me(user: UserModel = Depends(get_current_user)) -> UserProfile:
    return UserProfile(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        institution=user.institution,
        plan=user.plan,
        created_at=user.created_at,
    )
