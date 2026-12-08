from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.dependencies import get_auth_service, require_admin
from app.core.config import Settings, get_settings
from app.services.auth_service import AuthService

router = APIRouter(prefix="/admin", tags=["admin"])


class RoleAssignRequest(BaseModel):
    role: str = Field(..., pattern="^(student|investigator|admin)$")


@router.get("/users")
def list_users(
    _admin: dict = Depends(require_admin),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.list_users_for_admin()


@router.patch("/users/{user_id}/role")
def assign_user_role(
    user_id: str,
    payload: RoleAssignRequest,
    admin: dict = Depends(require_admin),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.set_user_role(
        user_id,
        payload.role,
        actor_id=admin.get("sub", "admin"),
    )


@router.get("/settings")
def admin_settings(
    _admin: dict = Depends(require_admin),
    settings: Settings = Depends(get_settings),
):
    return {
        "supabase_configured": settings.is_supabase_configured,
        "key_mode": settings.key_mode,
        "email_configured": settings.email_configured,
        "whatsapp_configured": settings.whatsapp_configured,
        "sentence_transformers_enabled": settings.enable_sentence_transformers,
        "bucket": settings.supabase_bucket,
    }
