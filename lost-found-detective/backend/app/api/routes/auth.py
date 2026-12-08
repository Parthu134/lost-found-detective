import re
from typing import Optional

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from app.api.dependencies import (
    ADMIN_SESSION_COOKIE,
    get_auth_service,
    get_profile_repository,
    require_authenticated_actor,
    require_investigator,
)
from app.core.auth import issue_investigator_token, issue_student_token
from app.core.config import Settings, get_settings
from app.core.exceptions import ValidationError
from app.repositories.profile_repository import ProfileRepository
from app.schemas.auth_schema import (
    InvestigatorLoginRequest,
    InvestigatorLoginResponse,
    InvestigatorSessionResponse,
    StudentSessionRequest,
    StudentSessionResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    phone_whatsapp: Optional[str] = Field(default=None, max_length=32)
    institution: Optional[str] = Field(default=None, max_length=160)
    preferred_channel: str = Field(default="email")
    contact_consent: bool = True


class AdminLoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=160)
    password: str = Field(..., min_length=1, max_length=200)


@router.get("/me")
def get_me(actor: dict = Depends(require_authenticated_actor)):
    return actor


@router.post("/admin/login")
def admin_login(
    payload: AdminLoginRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
    auth_service: AuthService = Depends(get_auth_service),
):
    result = auth_service.authenticate_admin_login(
        username=payload.username,
        password=payload.password,
    )
    response.set_cookie(
        key=ADMIN_SESSION_COOKIE,
        value=result["access_token"],
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.token_ttl_seconds,
        path="/",
    )
    return {
        "authenticated": True,
        "role": result["role"],
        "full_name": result.get("full_name", "Campus Administrator"),
        "email": result.get("email"),
        "auth_provider": result.get("auth_provider", "admin_session"),
        "must_change_password": bool(result.get("must_change_password", False)),
        "access_token": result["access_token"],
    }


@router.get("/admin/session")
def admin_session(actor: dict = Depends(require_investigator)):
    return {
        "authenticated": True,
        "role": actor.get("role"),
        "full_name": actor.get("full_name") or "Campus Administrator",
        "email": actor.get("email"),
        "must_change_password": bool(actor.get("must_change_password", False)),
    }


@router.post("/admin/logout")
def admin_logout(response: Response, settings: Settings = Depends(get_settings)):
    response.delete_cookie(
        key=ADMIN_SESSION_COOKIE,
        path="/",
        samesite=settings.cookie_samesite,
    )
    return {"authenticated": False, "logged_out": True}


@router.post("/me/profile")
def update_my_profile(
    payload: ProfileUpdateRequest,
    actor: dict = Depends(require_authenticated_actor),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.update_own_profile(
        actor,
        full_name=payload.full_name,
        phone_whatsapp=payload.phone_whatsapp,
        institution=payload.institution,
        preferred_channel=payload.preferred_channel,
        contact_consent=payload.contact_consent,
    )


@router.post("/investigator/login", response_model=InvestigatorLoginResponse)
def investigator_login(
    payload: InvestigatorLoginRequest,
    settings: Settings = Depends(get_settings),
):
    return issue_investigator_token(payload.passcode, settings)


@router.get("/investigator/session", response_model=InvestigatorSessionResponse)
def investigator_session(claims: dict = Depends(require_investigator)):
    return {"authenticated": True, "role": claims["role"]}


@router.post("/student/session", response_model=StudentSessionResponse)
def student_session(
    payload: StudentSessionRequest,
    settings: Settings = Depends(get_settings),
    profile_repo: ProfileRepository = Depends(get_profile_repository),
):
    full_name = payload.full_name.strip()
    email = (payload.email or "").strip().lower()
    phone = (payload.phone_whatsapp or "").strip()
    pref = (payload.preferred_channel or "email").strip().lower()
    if pref not in ("email", "whatsapp", "both"):
        pref = "email"

    if not email and not phone:
        slug = re.sub(r"[^a-z0-9]+", "-", full_name.lower()).strip("-") or "student"
        student_key = f"student:{slug}"
    else:
        student_key = email or f"wa:{phone}"

    if len(full_name) < 2:
        raise ValidationError("Full name must be at least 2 characters.")

    profile = profile_repo.upsert_student_profile(
        student_key,
        {
            "full_name": full_name,
            "email": email or None,
            "phone_whatsapp": phone or None,
            "preferred_channel": pref,
            "contact_consent": payload.contact_consent,
        },
    )
    return issue_student_token(
        student_key=student_key,
        full_name=full_name,
        profile_id=str(profile.get("id")) if profile.get("id") else None,
        settings=settings,
    )
