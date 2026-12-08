import logging
from typing import Optional

from fastapi import APIRouter, Depends, Query
import requests

from app.api.dependencies import (
    get_communication_service,
    get_investigation_automation_service,
    get_investigator_service,
    get_item_repository,
    get_matching_service,
    get_recovery_service,
    require_investigator,
)
from app.core.exceptions import AppError, NotFoundError

logger = logging.getLogger(__name__)
from app.repositories.item_repository import ItemRepository
from app.schemas.investigator_schema import (
    HandoverConfirmRequest,
    InvestigatorMatchReviewItem,
    MatchDecisionRequest,
    NotificationPreviewRequest,
    NotificationSendRequest,
    OverviewResponse,
    UpdateItemStatusRequest,
    VerificationDecisionRequest,
)
from app.schemas.item_schema import InvestigatorItemResponse
from app.schemas.match_schema import InvestigationResponse
from app.schemas.verification_schema import RecoverResponse
from app.services.communication_service import CommunicationService
from app.services.investigation_automation_service import InvestigationAutomationService
from app.services.investigator_service import InvestigatorService
from app.services.matching_service import MatchingService
from app.services.recovery_service import RecoveryService

router = APIRouter(prefix="/investigator", tags=["investigator"])


@router.get("/overview", response_model=OverviewResponse)
def overview(
    _claims: dict = Depends(require_investigator),
    service: InvestigatorService = Depends(get_investigator_service),
):
    return service.get_overview()


@router.get("/items", response_model=list[InvestigatorItemResponse])
def investigator_items(
    item_type: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    workflow_status: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    _claims: dict = Depends(require_investigator),
    service: InvestigatorService = Depends(get_investigator_service),
):
    return service.list_items_for_investigator(
        item_type=item_type,
        status=status,
        workflow_status=workflow_status,
        category=category,
        location=location,
        q=q,
    )


@router.patch("/items/{item_id}/status", response_model=InvestigatorItemResponse)
def update_item_status(
    item_id: str,
    payload: UpdateItemStatusRequest,
    claims: dict = Depends(require_investigator),
    service: InvestigatorService = Depends(get_investigator_service),
):
    return service.update_item_workflow_status(
        item_id,
        workflow_status=payload.workflow_status,
        actor_id=claims.get("sub", "campus-investigator"),
        actor_role=claims.get("role", "investigator"),
    )


@router.get("/matches/{lost_item_id}", response_model=InvestigationResponse)
def investigator_matches(
    lost_item_id: str,
    _claims: dict = Depends(require_investigator),
    service: MatchingService = Depends(get_matching_service),
):
    return service.find_matches_for_investigator(lost_item_id)


@router.get("/reviews", response_model=list[InvestigatorMatchReviewItem])
def list_reviews(
    _claims: dict = Depends(require_investigator),
    service: InvestigatorService = Depends(get_investigator_service),
):
    return service.list_potential_match_reviews()


@router.post("/reviews")
def review_decision(
    payload: MatchDecisionRequest,
    claims: dict = Depends(require_investigator),
    service: InvestigatorService = Depends(get_investigator_service),
):
    return service.submit_match_decision(
        lost_item_id=payload.lost_item_id,
        found_item_id=payload.found_item_id,
        decision=payload.decision,
        notes=payload.notes,
        actor_id=claims.get("sub", "campus-investigator"),
        actor_role=claims.get("role", "investigator"),
    )


@router.post("/notifications/preview")
def preview_notifications(
    payload: NotificationPreviewRequest,
    _claims: dict = Depends(require_investigator),
    comm: CommunicationService = Depends(get_communication_service),
):
    return comm.preview_notifications(
        lost_item_id=payload.lost_item_id,
        found_item_id=payload.found_item_id,
        channel=payload.channel,
        target=payload.target,
    )


@router.post("/notifications/send")
def send_notifications(
    payload: NotificationSendRequest,
    claims: dict = Depends(require_investigator),
    comm: CommunicationService = Depends(get_communication_service),
):
    return comm.send_notifications(
        lost_item_id=payload.lost_item_id,
        found_item_id=payload.found_item_id,
        channel=payload.channel,
        target=payload.target,
        confirm=payload.confirm,
        allow_resend=payload.allow_resend,
        custom_subject=payload.custom_subject,
        custom_lost_message=payload.custom_lost_message,
        custom_found_message=payload.custom_found_message,
        actor_id=claims.get("sub", "campus-investigator"),
        actor_role=claims.get("role", "investigator"),
    )


@router.get("/notifications")
def list_notifications(
    match_id: Optional[str] = Query(default=None),
    _claims: dict = Depends(require_investigator),
    comm: CommunicationService = Depends(get_communication_service),
):
    return comm.list_history(match_id=match_id)


@router.post("/handover/{found_item_id}", response_model=RecoverResponse)
def coordinate_handover(
    found_item_id: str,
    payload: HandoverConfirmRequest,
    claims: dict = Depends(require_investigator),
    recovery_service: RecoveryService = Depends(get_recovery_service),
):
    return recovery_service.confirm_recovery(
        found_item_id,
        lost_item_id=payload.lost_item_id,
        handover_notes=payload.handover_notes,
        role=claims.get("role", "investigator"),
        actor_id=claims.get("sub", "campus-investigator"),
        require_verified_review=True,
    )


@router.get("/audits")
def list_audits(
    _claims: dict = Depends(require_investigator),
    service: InvestigatorService = Depends(get_investigator_service),
):
    return service.list_audit_logs()


@router.get("/agents")
def agent_monitor(
    _claims: dict = Depends(require_investigator),
    service: InvestigatorService = Depends(get_investigator_service),
):
    return service.get_agent_monitor()


@router.get("/recovery")
def recovery_and_audit(
    _claims: dict = Depends(require_investigator),
    service: InvestigatorService = Depends(get_investigator_service),
):
    return service.get_recovery_and_audit()


@router.get("/investigations")
def list_automated_investigations(
    lost_item_id: Optional[str] = Query(default=None),
    _claims: dict = Depends(require_investigator),
    service: InvestigatorService = Depends(get_investigator_service),
):
    return service.get_automated_investigations(lost_item_id=lost_item_id)


@router.post("/investigations/{item_id}/run")
def run_automated_investigation(
    item_id: str,
    _claims: dict = Depends(require_investigator),
    item_repo: ItemRepository = Depends(get_item_repository),
    automation: InvestigationAutomationService = Depends(get_investigation_automation_service),
):
    item = item_repo.get_by_id(item_id)
    if not item:
        raise NotFoundError("Item report not found.")
    return automation.investigate_item(item)


@router.post("/verification/decision")
def decide_verification(
    payload: VerificationDecisionRequest,
    claims: dict = Depends(require_investigator),
    service: InvestigatorService = Depends(get_investigator_service),
    comm: CommunicationService = Depends(get_communication_service),
):
    review = service.decide_ownership_verification(
        lost_item_id=payload.lost_item_id,
        found_item_id=payload.found_item_id,
        decision=payload.decision,
        notes=payload.notes,
        actor_id=claims.get("sub", "campus-investigator"),
        actor_role=claims.get("role", "investigator"),
    )
    if payload.decision == "verified":
        try:
            comm.notify_ownership_confirmed(payload.lost_item_id, payload.found_item_id)
        except (AppError, requests.RequestException) as exc:
            logger.warning("Ownership confirmation notification failed: %s", exc)
    return review
