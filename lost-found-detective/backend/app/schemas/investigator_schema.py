from typing import Any, Optional
from pydantic import BaseModel, Field

from .item_schema import InvestigatorItemResponse
from .match_schema import MatchReasonSchema


class UpdateItemStatusRequest(BaseModel):
    workflow_status: str = Field(..., min_length=2, max_length=60)


class MatchDecisionRequest(BaseModel):
    lost_item_id: str = Field(..., min_length=1)
    found_item_id: str = Field(..., min_length=1)
    decision: str = Field(
        ...,
        pattern="^(approved|rejected|further_review|APPROVED|REJECTED|NEEDS_REVIEW|needs_review)$",
    )
    notes: Optional[str] = Field(default=None, max_length=500)


class InvestigatorMatchReviewItem(BaseModel):
    match_id: str
    lost_item: InvestigatorItemResponse
    found_item: InvestigatorItemResponse
    score: float
    confidence_band: str
    reasons: list[MatchReasonSchema]
    explanation: str
    human_explanation: Optional[str] = None
    disclaimer: str
    review_status: str
    verification_status: str
    reviewed_by: Optional[str] = None
    notes: Optional[str] = None
    updated_at: Optional[str] = None
    notifications_count: int


class NotificationPreviewRequest(BaseModel):
    lost_item_id: str = Field(..., min_length=1)
    found_item_id: str = Field(..., min_length=1)
    channel: str = Field(..., pattern="^(email|whatsapp)$")
    target: str = Field(default="both", pattern="^(lost_reporter|found_reporter|both)$")


class NotificationSendRequest(BaseModel):
    lost_item_id: str = Field(..., min_length=1)
    found_item_id: str = Field(..., min_length=1)
    channel: str = Field(..., pattern="^(email|whatsapp)$")
    target: str = Field(default="both", pattern="^(lost_reporter|found_reporter|both)$")
    confirm: bool = False
    allow_resend: bool = False
    custom_subject: Optional[str] = Field(default=None, max_length=200)
    custom_lost_message: Optional[str] = Field(default=None, max_length=2000)
    custom_found_message: Optional[str] = Field(default=None, max_length=2000)


class VerificationDecisionRequest(BaseModel):
    lost_item_id: str = Field(..., min_length=1)
    found_item_id: str = Field(..., min_length=1)
    decision: str = Field(..., pattern="^(verified|failed|pending)$")
    notes: Optional[str] = Field(default=None, max_length=500)


class HandoverConfirmRequest(BaseModel):
    lost_item_id: str = Field(..., min_length=1)
    handover_notes: Optional[str] = Field(default=None, max_length=500)


class OverviewResponse(BaseModel):
    stats: dict[str, Any]
    recent_activity: list[dict[str, Any]]
