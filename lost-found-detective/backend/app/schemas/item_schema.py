from typing import Any, Optional
from pydantic import BaseModel


class ItemResponse(BaseModel):
    id: str
    item_type: str
    title: str
    category: str
    description: str
    location: str
    reported_at: str
    image_url: str
    visual_hash: Optional[str] = None
    dominant_color: Optional[list[int]] = None
    status: str
    workflow_status: str = "reported"
    status_label: str = "Reported"
    created_at: Optional[str] = None


class InvestigatorItemResponse(ItemResponse):
    reporter_id: Optional[str] = None
    reporter_student_key: Optional[str] = None
    reporter_name: Optional[str] = None
    reporter_email: Optional[str] = None
    reporter_phone: Optional[str] = None
    preferred_channel: Optional[str] = "email"
    contact_consent: Optional[bool] = True


class CreateItemResponse(InvestigatorItemResponse):
    vision_analysis: Optional[dict[str, Any]] = None


class HealthResponse(BaseModel):
    status: str
    supabase_configured: bool
    supabase_connected: bool
    key_mode: str
    warning: Optional[str] = None
    db_error: Optional[str] = None
    agents: Optional[list[str]] = None
