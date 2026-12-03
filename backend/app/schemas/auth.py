from datetime import datetime
from typing import Optional
from pydantic import Field
from app.schemas.domain import CamelModel


class RegisterRequest(CamelModel):
    email: str
    password: str = Field(min_length=8)
    full_name: str = "Student"
    institution: str = "DTETI UGM"


class LoginRequest(CamelModel):
    email: str
    password: str


class RefreshTokenRequest(CamelModel):
    refresh_token: str


class UserProfile(CamelModel):
    id: str
    email: str
    full_name: str
    institution: str
    plan: str = "free"
    created_at: datetime


class UpdateUserProfileRequest(CamelModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    institution: Optional[str] = None


class AuthTokenResponse(CamelModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserProfile
