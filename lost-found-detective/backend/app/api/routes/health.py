from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_role, get_health_service
from app.core.config import Settings, get_settings
from app.schemas.item_schema import HealthResponse
from app.services.health_service import HealthService

router = APIRouter()


@router.get("/")
def root(settings: Settings = Depends(get_settings)):
    return {
        "message": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
    }


@router.get("/health", response_model=HealthResponse, response_model_exclude_none=True)
def health(
    role: str = Depends(get_current_role),
    service: HealthService = Depends(get_health_service),
):
    return service.check_health(role=role)
