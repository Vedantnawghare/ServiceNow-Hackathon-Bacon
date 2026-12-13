from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=160, description="Institutional ID or University Email")
    password: str = Field(..., min_length=6, max_length=128)
    remember_me: bool = False


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., min_length=10)


class UserProfileResponse(BaseModel):
    id: int
    institutional_id: str
    email: str
    role: str
    full_name: str
    preferred_language: str
    voice_input_enabled: bool
    department_name: Optional[str] = None
    department_name_hi: Optional[str] = None
    academic_year: Optional[str] = None
    program_name: Optional[str] = None
    staff_title: Optional[str] = None
    office_location: Optional[str] = None
    last_login_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserProfileResponse


class UpdatePreferencesRequest(BaseModel):
    preferred_language: Optional[str] = Field(None, pattern="^(en|hi)$")
    voice_input_enabled: Optional[bool] = None
    department_id: Optional[int] = None


class SsoStatusResponse(BaseModel):
    sso_enabled: bool
    provider: str
    demo_mode: bool
    oidc_issuer_url: Optional[str] = None
