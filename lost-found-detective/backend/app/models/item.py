from dataclasses import dataclass, field
from typing import Any, Optional

LOST_WORKFLOW_LABELS = {
    "reported": "Reported",
    "searching": "Searching",
    "possible_match_found": "Possible Match Found",
    "verification_pending": "Verification Pending",
    "recovered": "Recovered",
}

FOUND_WORKFLOW_LABELS = {
    "reported": "Reported",
    "under_investigation": "Under Investigation",
    "potential_owner_found": "Potential Owner Found",
    "handover_pending": "Handover Pending",
    "returned_to_owner": "Returned to Owner",
}


def resolve_workflow_status(row: dict[str, Any]) -> str:
    status = row.get("status", "open")
    wf = row.get("workflow_status")
    item_type = row.get("item_type", "lost")
    if status == "recovered":
        return "recovered" if item_type == "lost" else "returned_to_owner"
    if status == "matched":
        if wf in ("verification_pending", "handover_pending"):
            return wf
        return "verification_pending" if item_type == "lost" else "handover_pending"
    if wf:
        return wf
    return "reported"


def resolve_workflow_label(item_type: str, workflow_status: str) -> str:
    if item_type == "lost":
        return LOST_WORKFLOW_LABELS.get(workflow_status, "Reported")
    return FOUND_WORKFLOW_LABELS.get(workflow_status, "Reported")


@dataclass
class ItemEntity:
    """Domain entity representing a lost or found campus item record."""

    id: Optional[str]
    item_type: str
    title: str
    category: str
    description: str
    location: str
    reported_at: str
    image_url: str
    visual_hash: Optional[str] = None
    dominant_color: Optional[list[int]] = None
    private_clue: Optional[str] = None
    status: str = "open"
    workflow_status: str = "reported"
    user_id: Optional[str] = None
    reporter_id: Optional[str] = None
    reporter_student_key: Optional[str] = None
    reporter_name: Optional[str] = None
    reporter_email: Optional[str] = None
    reporter_phone: Optional[str] = None
    preferred_channel: str = "email"
    contact_consent: bool = True
    created_at: Optional[str] = None

    @classmethod
    def from_record(cls, row: dict[str, Any]) -> "ItemEntity":
        wf = resolve_workflow_status(row)
        return cls(
            id=row.get("id"),
            item_type=row.get("item_type", ""),
            title=row.get("title", ""),
            category=row.get("category", ""),
            description=row.get("description", ""),
            location=row.get("location", ""),
            reported_at=row.get("reported_at", ""),
            image_url=row.get("image_url", ""),
            visual_hash=row.get("visual_hash"),
            dominant_color=row.get("dominant_color"),
            private_clue=row.get("private_clue"),
            status=row.get("status", "open"),
            workflow_status=wf,
            user_id=row.get("user_id"),
            reporter_id=row.get("reporter_id"),
            reporter_student_key=row.get("reporter_student_key"),
            reporter_name=row.get("reporter_name"),
            reporter_email=row.get("reporter_email"),
            reporter_phone=row.get("reporter_phone"),
            preferred_channel=row.get("preferred_channel") or "email",
            contact_consent=True if row.get("contact_consent") is None else bool(row.get("contact_consent")),
            created_at=row.get("created_at"),
        )

    def is_owned_by(self, actor: dict[str, Any]) -> bool:
        actor_uid = actor.get("user_id")
        actor_key = actor.get("student_key")
        if actor_uid and self.user_id and str(self.user_id) == str(actor_uid):
            return True
        if actor_key and self.reporter_student_key and self.reporter_student_key == actor_key:
            return True
        return False

    def to_public_dict(self) -> dict[str, Any]:
        """Student-safe item payload: strips private_clue and all reporter contact info."""
        return {
            "id": self.id,
            "item_type": self.item_type,
            "title": self.title,
            "category": self.category,
            "description": self.description,
            "location": self.location,
            "reported_at": self.reported_at,
            "image_url": self.image_url,
            "visual_hash": self.visual_hash,
            "dominant_color": self.dominant_color,
            "status": self.status,
            "workflow_status": self.workflow_status,
            "status_label": resolve_workflow_label(self.item_type, self.workflow_status),
            "created_at": self.created_at,
        }

    def to_investigator_dict(self) -> dict[str, Any]:
        """Investigator payload: includes permitted reporter contact metadata, NEVER private_clue."""
        data = self.to_public_dict()
        data.update(
            {
                "user_id": self.user_id,
                "reporter_id": self.reporter_id,
                "reporter_student_key": self.reporter_student_key,
                "reporter_name": self.reporter_name,
                "reporter_email": self.reporter_email,
                "reporter_phone": self.reporter_phone,
                "preferred_channel": self.preferred_channel,
                "contact_consent": self.contact_consent,
            }
        )
        return data


@dataclass
class VisionFeatures:
    """Extracted visual features for an uploaded item image."""

    visual_hash: str
    dhash: str
    dominant_color: list[int]
    dominant_color_name: str
    palette: list[dict[str, Any]]
    brightness: float
    contrast: float
    edge_density: float
    orientation: str
    object_category: str
    characteristics: list[str] = field(default_factory=list)
    agent_trace: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "visual_hash": self.visual_hash,
            "dhash": self.dhash,
            "dominant_color": self.dominant_color,
            "dominant_color_name": self.dominant_color_name,
            "palette": self.palette,
            "brightness": self.brightness,
            "contrast": self.contrast,
            "edge_density": self.edge_density,
            "orientation": self.orientation,
            "object_category": self.object_category,
            "characteristics": self.characteristics,
            "agent_trace": self.agent_trace,
        }
