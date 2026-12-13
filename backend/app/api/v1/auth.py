from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
import jwt as pyjwt
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.constants import UserRole
from app.database.session import get_db
from app.models.users import Department, User
from app.schemas.auth import (
    LoginRequest,
    RefreshTokenRequest,
    SsoStatusResponse,
    TokenResponse,
    UpdatePreferencesRequest,
    UserProfileResponse,
)
from app.security.dependencies import get_current_user
from app.security.jwt import create_access_token, create_refresh_token, decode_token
from app.security.password import verify_password
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _build_user_profile(user: User) -> UserProfileResponse:
    dept_name = None
    dept_name_hi = None
    academic_year = None
    program_name = None
    staff_title = None
    office_location = None

    if user.role == UserRole.STUDENT.value and user.student_profile:
        sp = user.student_profile
        academic_year = sp.academic_year
        program_name = sp.program_name
        if sp.department:
            dept_name = sp.department.name
            dept_name_hi = sp.department.name_hi
    elif user.role == UserRole.COUNSELLOR.value and user.counsellor_profile:
        cp = user.counsellor_profile
        staff_title = cp.title
        office_location = cp.office_location
        if cp.department:
            dept_name = cp.department.name
            dept_name_hi = cp.department.name_hi

    return UserProfileResponse(
        id=user.id,
        institutional_id=user.institutional_id,
        email=user.email,
        role=user.role,
        full_name=user.full_name,
        preferred_language=user.preferred_language,
        voice_input_enabled=user.voice_input_enabled,
        department_name=dept_name,
        department_name_hi=dept_name_hi,
        academic_year=academic_year,
        program_name=program_name,
        staff_title=staff_title,
        office_location=office_location,
        last_login_at=user.last_login_at,
    )


@router.get("/sso-status", response_model=SsoStatusResponse)
def get_sso_status() -> SsoStatusResponse:
    settings = get_settings()
    return SsoStatusResponse(
        sso_enabled=settings.SSO_ENABLED,
        provider="University Institutional OIDC / SAML 2.0",
        demo_mode=settings.DEMO_MODE,
        oidc_issuer_url=settings.OIDC_ISSUER_URL or None,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    settings = get_settings()
    ident = payload.identifier.strip().lower()

    user = (
        db.query(User)
        .filter(
            or_(
                func.lower(User.email) == ident,
                func.lower(User.institutional_id) == ident,
            )
        )
        .first()
    )

    if not user or not verify_password(payload.password, user.password_hash):
        record_audit_log(
            db,
            actor_user_id=user.id if user else None,
            actor_role=user.role if user else "anonymous",
            action="login_failed",
            resource_type="auth",
            resource_id=ident,
            details={"reason": "invalid_credentials"},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid institutional ID / email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This institutional account is currently inactive. Contact university IT.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    expires_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES * (4 if payload.remember_me else 1)

    access_token = create_access_token(
        subject=user.institutional_id,
        role=user.role,
        user_id=user.id,
        expires_delta=timedelta(minutes=expires_minutes),
    )
    refresh_token = create_refresh_token(subject=user.institutional_id, role=user.role, user_id=user.id)

    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="login_success",
        resource_type="auth",
        resource_id=str(user.id),
        details={"remember_me": payload.remember_me},
    )
    db.commit()
    db.refresh(user)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in_minutes=expires_minutes,
        user=_build_user_profile(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_session(payload: RefreshTokenRequest, db: Session = Depends(get_db)) -> TokenResponse:
    settings = get_settings()
    try:
        decoded = decode_token(payload.refresh_token)
    except pyjwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token.")

    if decoded.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type.")

    user = db.query(User).filter(User.id == decoded.get("uid"), User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")

    access_token = create_access_token(subject=user.institutional_id, role=user.role, user_id=user.id)
    new_refresh = create_refresh_token(subject=user.institutional_id, role=user.role, user_id=user.id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=_build_user_profile(user),
    )


@router.get("/me", response_model=UserProfileResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserProfileResponse:
    return _build_user_profile(current_user)


@router.patch("/me/preferences", response_model=UserProfileResponse)
def update_preferences(
    payload: UpdatePreferencesRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language
    if payload.voice_input_enabled is not None:
        current_user.voice_input_enabled = payload.voice_input_enabled
    if payload.department_id is not None and current_user.role == UserRole.STUDENT.value and current_user.student_profile:
        dept = db.query(Department).filter(Department.id == payload.department_id).first()
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")
        current_user.student_profile.department_id = dept.id

    db.commit()
    db.refresh(current_user)
    return _build_user_profile(current_user)


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="logout",
        resource_type="auth",
        resource_id=str(current_user.id),
    )
    db.commit()
    return {"status": "logged_out"}
