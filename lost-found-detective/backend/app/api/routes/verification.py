from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_role, get_verification_service
from app.schemas.verification_schema import VerifyRequest, VerifyResponse
from app.services.verification_service import VerificationService

router = APIRouter(tags=["verification"])


@router.post("/verify", response_model=VerifyResponse, response_model_exclude_none=True)
def verify_ownership(
    payload: VerifyRequest,
    role: str = Depends(get_current_role),
    service: VerificationService = Depends(get_verification_service),
):
    return service.verify_claim(
        lost_item_id=payload.lost_item_id,
        found_item_id=payload.found_item_id,
        answer=payload.answer,
        role=role,
    )
