import logging
from typing import Any, Optional

import requests

from app.ai.image_analyzer import ImageAnalyzer
from app.core.config import Settings
from app.core.exceptions import (
    AppError,
    ForbiddenError,
    NotFoundError,
    PayloadTooLargeError,
    ValidationError,
)
from app.models.item import ItemEntity
from app.repositories.item_repository import ItemRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.storage_repository import StorageRepository
from app.utils.helpers import validate_iso_datetime

logger = logging.getLogger(__name__)


class ItemService:
    """Business logic for creating, listing, and scoping lost/found items."""

    def __init__(
        self,
        item_repo: ItemRepository,
        storage_repo: StorageRepository,
        image_analyzer: ImageAnalyzer,
        settings: Settings,
        profile_repo: Optional[ProfileRepository] = None,
        automation_service: Optional[Any] = None,
    ) -> None:
        self.item_repo = item_repo
        self.storage_repo = storage_repo
        self.image_analyzer = image_analyzer
        self.settings = settings
        self.profile_repo = profile_repo
        self.automation_service = automation_service

    def list_public_items(
        self,
        *,
        item_type: Optional[str] = None,
        status: Optional[str] = None,
        category: Optional[str] = None,
        q: Optional[str] = None,
        limit: int = 100,
        actor: Optional[dict[str, Any]] = None,
        only_mine: bool = False,
    ) -> list[dict[str, Any]]:
        rows = self.item_repo.list_items(
            item_type=item_type,
            status=status,
            category=category,
            limit=limit,
        )
        entities = [ItemEntity.from_record(row) for row in rows]
        if only_mine:
            if not actor or not (actor.get("user_id") or actor.get("student_key")):
                return []
            entities = [e for e in entities if e.is_owned_by(actor)]

        items = [e.to_public_dict() for e in entities]
        if q and q.strip():
            needle = q.strip().lower()
            items = [
                row
                for row in items
                if needle in (row.get("title") or "").lower()
                or needle in (row.get("description") or "").lower()
                or needle in (row.get("location") or "").lower()
                or needle in (row.get("category") or "").lower()
            ]
        return items

    def get_public_item(
        self,
        item_id: str,
        *,
        actor: dict[str, Any],
    ) -> dict[str, Any]:
        row = self.item_repo.get_by_id(item_id)
        if not row:
            raise NotFoundError("Item not found")
        entity = ItemEntity.from_record(row)
        if actor.get("role") in ("investigator", "admin"):
            return entity.to_investigator_dict()
        if (entity.user_id or entity.reporter_student_key) and not entity.is_owned_by(actor):
            raise ForbiddenError("You can only view full details for your own reports.")
        return entity.to_public_dict()

    def _validate_item_inputs(
        self,
        *,
        item_type: str,
        title: str,
        category: str,
        description: str,
        location: str,
        reported_at: str,
        private_clue: str,
        image_bytes: bytes,
    ) -> dict[str, str]:
        normalized_type = (item_type or "").strip().lower()
        if normalized_type not in ("lost", "found"):
            raise ValidationError("item_type must be 'lost' or 'found'")

        clean_title = (title or "").strip()
        clean_category = (category or "").strip()
        clean_description = (description or "").strip()
        clean_location = (location or "").strip()
        clean_clue = (private_clue or "").strip()

        if len(clean_title) < 2:
            raise ValidationError("Item title must be at least 2 characters.")
        if len(clean_description) < 5:
            raise ValidationError("Description must be at least 5 characters.")
        if len(clean_location) < 2:
            raise ValidationError("Campus location must be at least 2 characters.")
        if not clean_category:
            raise ValidationError("Category is required.")
        if normalized_type == "found" and len(clean_clue) < 3:
            raise ValidationError("Finder must enter a private clue of at least 3 characters.")

        valid_reported_at = validate_iso_datetime(reported_at)
        if not image_bytes:
            raise ValidationError("Please upload a non-empty image file.")
        if len(image_bytes) > self.settings.max_image_bytes:
            raise PayloadTooLargeError("Please upload an image smaller than 5 MB.")

        return {
            "item_type": normalized_type,
            "title": clean_title,
            "category": clean_category,
            "description": clean_description,
            "location": clean_location,
            "reported_at": valid_reported_at,
            "private_clue": clean_clue,
        }

    def _resolve_reporter_contact(
        self,
        *,
        actor: dict[str, Any],
        reporter_name: str,
        reporter_email: str,
        reporter_phone: str,
        preferred_channel: str,
        contact_consent: bool,
    ) -> dict[str, Any]:
        clean_name = (reporter_name or actor.get("full_name") or "").strip()
        clean_email = (reporter_email or actor.get("email") or "").strip().lower()
        clean_phone = (reporter_phone or actor.get("phone_whatsapp") or "").strip()
        clean_pref = (preferred_channel or "email").strip().lower()
        if clean_pref not in ("email", "whatsapp", "both"):
            clean_pref = "email"

        user_id = actor.get("user_id")
        student_key = actor.get("student_key") or (clean_email if clean_email else None)
        reporter_id = None
        if self.profile_repo and (user_id or student_key):
            prof = (
                (self.profile_repo.get_by_user_id(str(user_id)) if user_id else None)
                or (self.profile_repo.get_by_student_key(student_key) if student_key else None)
            )
            if not prof and clean_name and student_key:
                prof = self.profile_repo.upsert_student_profile(
                    student_key,
                    {
                        "user_id": user_id,
                        "full_name": clean_name,
                        "email": clean_email or None,
                        "phone_whatsapp": clean_phone or None,
                        "preferred_channel": clean_pref,
                        "contact_consent": contact_consent,
                    },
                )
            if prof:
                reporter_id = prof.get("id")
                clean_name = clean_name or prof.get("full_name", "")
                clean_email = clean_email or (prof.get("email") or "")
                clean_phone = clean_phone or (prof.get("phone_whatsapp") or "")

        return {
            "user_id": user_id,
            "student_key": student_key,
            "reporter_id": reporter_id,
            "reporter_name": clean_name or None,
            "reporter_email": clean_email or None,
            "reporter_phone": clean_phone or None,
            "preferred_channel": clean_pref,
        }

    def _trigger_automated_investigation(self, created_row: dict[str, Any]) -> dict[str, Any]:
        if not (self.automation_service and created_row.get("id")):
            return created_row
        try:
            self.automation_service.investigate_item(created_row)
            refreshed = self.item_repo.get_by_id(str(created_row["id"]))
            return refreshed or created_row
        except (AppError, requests.RequestException) as exc:
            logger.warning("Automated investigation failed post-submit for %s: %s", created_row.get("id"), exc)
            return created_row

    def create_item(
        self,
        *,
        item_type: str,
        title: str,
        category: str,
        description: str,
        location: str,
        reported_at: str,
        private_clue: str,
        image_bytes: bytes,
        image_filename: str,
        image_content_type: str,
        actor: Optional[dict[str, Any]] = None,
        reporter_name: str = "",
        reporter_email: str = "",
        reporter_phone: str = "",
        preferred_channel: str = "email",
        contact_consent: bool = True,
    ) -> dict[str, Any]:
        """Validate, analyze image features, persist report, and run automated matching."""
        actor = actor or {"role": "student"}
        role = actor.get("role", "student")
        validated = self._validate_item_inputs(
            item_type=item_type,
            title=title,
            category=category,
            description=description,
            location=location,
            reported_at=reported_at,
            private_clue=private_clue,
            image_bytes=image_bytes,
        )
        contact = self._resolve_reporter_contact(
            actor=actor,
            reporter_name=reporter_name,
            reporter_email=reporter_email,
            reporter_phone=reporter_phone,
            preferred_channel=preferred_channel,
            contact_consent=contact_consent,
        )

        vision_features = self.image_analyzer.analyze(
            image_bytes, category_hint=validated["category"]
        )
        image_url = self.storage_repo.upload_image(
            image_bytes,
            image_filename or "item.jpg",
            image_content_type or "image/jpeg",
        )

        payload: dict[str, Any] = {
            "user_id": contact["user_id"],
            "item_type": validated["item_type"],
            "title": validated["title"],
            "category": validated["category"],
            "description": validated["description"],
            "location": validated["location"],
            "reported_at": validated["reported_at"],
            "image_url": image_url,
            "visual_hash": vision_features.visual_hash,
            "dominant_color": vision_features.dominant_color,
            "private_clue": validated["private_clue"] if validated["item_type"] == "found" else None,
            "status": "open",
            "workflow_status": "reported",
            "reporter_id": contact["reporter_id"],
            "reporter_student_key": contact["student_key"],
            "reporter_name": contact["reporter_name"],
            "reporter_email": contact["reporter_email"],
            "reporter_phone": contact["reporter_phone"],
            "preferred_channel": contact["preferred_channel"],
            "contact_consent": contact_consent,
        }
        created_row = self.item_repo.create(payload)
        created_row = self._trigger_automated_investigation(created_row)
        entity = ItemEntity.from_record(created_row)
        if role in ("investigator", "admin"):
            res = entity.to_investigator_dict()
            res["vision_analysis"] = vision_features.to_dict()
            return res
        return entity.to_public_dict()
