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
    summary="Register a new user account",
    responses={409: {"description": "Email is already registered."}},
)
def register(
    body: RegisterRequest,
    session: Session = Depends(get_session),
) -> AuthTokenResponse:
    """Create a new user on the `free` plan and return access & refresh JWT tokens."""
    return register_user_service(session, body)


@router.post(
    "/login",
    response_model=AuthTokenResponse,
    summary="Log in with email and password",
    responses={401: {"description": "Invalid email or password."}},
)
def login(
    body: LoginRequest,
    session: Session = Depends(get_session),
) -> AuthTokenResponse:
    """Authenticate an existing user and return access & refresh JWT tokens."""
    return login_user_service(session, body)


@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
    summary="Refresh access token",
    responses={401: {"description": "Invalid or expired refresh token."}},
)
def refresh(
    body: RefreshTokenRequest,
    session: Session = Depends(get_session),
) -> AuthTokenResponse:
    """Exchange a valid refresh token for a new access & refresh token pair."""
    return refresh_token_service(session, body.refresh_token)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke current bearer token",
)
def logout(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> None:
    """Revoke the provided bearer access token if present."""
    if credentials is not None:
        revoke_token(credentials.credentials)


@router.get(
    "/me",
    response_model=UserProfile,
    summary="Get authenticated user profile",
    responses={401: {"description": "Missing or invalid bearer token."}},
)
def get_me(user: UserModel = Depends(get_current_user)) -> UserProfile:
    """Return the currently authenticated user's profile and subscription plan."""
    return UserProfile(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        institution=user.institution,
        plan=user.plan,
        created_at=user.created_at,
    )
