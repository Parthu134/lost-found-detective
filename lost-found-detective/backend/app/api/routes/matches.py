from fastapi import APIRouter, Depends

from app.api.dependencies import get_matching_service, require_authenticated_actor
from app.schemas.match_schema import InvestigationResponse, StudentInvestigationResponse
from app.services.matching_service import MatchingService

router = APIRouter(prefix="/matches", tags=["matches"])


@router.get(
    "/{lost_item_id}",
    response_model=StudentInvestigationResponse | InvestigationResponse,
)
def find_matches(
    lost_item_id: str,
    actor: dict = Depends(require_authenticated_actor),
    service: MatchingService = Depends(get_matching_service),
):
    if actor.get("role") in ("investigator", "admin"):
        return service.find_matches_for_investigator(lost_item_id)
    return service.find_matches_for_student(lost_item_id, actor=actor)
