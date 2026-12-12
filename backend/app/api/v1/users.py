from fastapi import APIRouter, Depends, status
from sqlmodel import Session
from app.infrastructure.db.models import UserModel
from app.infrastructure.db.session import get_session
from app.schemas.auth import UpdateUserProfileRequest, UserProfile
from app.services.auth_service import (
    delete_user_account_service,
    get_current_user,
    get_optional_user,
    update_user_profile_service,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/me",
    response_model=UserProfile,
    summary="Get current or demo user profile",
)
def get_my_profile(user: UserModel = Depends(get_optional_user)) -> UserProfile:
    """Return the authenticated user's profile, or the seeded demo user when unauthenticated."""
    return UserProfile(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        institution=user.institution,
        plan=user.plan,
        created_at=user.created_at,
    )


@router.patch(
    "/me",
    response_model=UserProfile,
    summary="Update current user profile",
)
def update_my_profile(
    body: UpdateUserProfileRequest,
    user: UserModel = Depends(get_optional_user),
    session: Session = Depends(get_session),
) -> UserProfile:
    """Update profile fields (`fullName`, `institution`, or demo `plan`) for the current user."""
    return update_user_profile_service(session, user, body)


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete current user account",
    responses={401: {"description": "Authentication required to delete an account."}},
)
def delete_my_account(
    user: UserModel = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> None:
    """Permanently delete the authenticated user account and all owned workspaces."""
    delete_user_account_service(session, user)
