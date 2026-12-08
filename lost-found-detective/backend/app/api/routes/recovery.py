from typing import Optional

from fastapi import APIRouter, Body, Depends

from app.api.dependencies import get_recovery_service, require_authenticated_actor
from app.schemas.verification_schema import RecoverRequest, RecoverResponse
from app.services.recovery_service import RecoveryService

router = APIRouter(tags=["recovery"])


@router.post(
    "/items/{item_id}/recover",
    response_model=RecoverResponse,
    response_model_exclude_none=True,
)
def recover_item(
    item_id: str,
    payload: Optional[RecoverRequest] = Body(default=None),
    actor: dict = Depends(require_authenticated_actor),
    service: RecoveryService = Depends(get_recovery_service),
):
    return service.confirm_recovery(
        item_id,
        lost_item_id=payload.lost_item_id if payload else None,
        handover_notes=payload.notes if payload else None,
        role=actor["role"],
        actor_id=actor.get("sub", "user"),
        actor=actor,
        require_verified_review=True,
    )
