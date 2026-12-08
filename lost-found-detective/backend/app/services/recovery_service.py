from datetime import datetime, timezone
import logging
import threading
from time import perf_counter
from typing import Any, Optional
import uuid

import requests

from app.ai.clue_verifier import requires_supervised_handover
from app.core.exceptions import AppError, ConflictError, ForbiddenError, NotFoundError
from app.models.item import ItemEntity
from app.repositories.item_repository import ItemRepository
from app.repositories.storage_repository import StorageRepository
from app.repositories.workflow_repository import WorkflowRepository

logger = logging.getLogger(__name__)
_IN_FLIGHT_LOCK = threading.Lock()
_IN_FLIGHT_IDS: set[str] = set()


class RecoveryService:
    """Manages verified handover confirmation, atomic record cleanup, and minimal recovery proof."""

    agent_name = "Recovery Agent"

    def __init__(
        self,
        item_repo: ItemRepository,
        workflow_repo: Optional[WorkflowRepository] = None,
        storage_repo: Optional[StorageRepository] = None,
    ) -> None:
        self.item_repo = item_repo
        self.workflow_repo = workflow_repo
        self.storage_repo = storage_repo

    def _authorize_and_validate(
        self,
        *,
        item_id: str,
        lost_item_id: Optional[str],
        role: str,
        actor: Optional[dict[str, Any]],
        require_verified_review: bool,
    ) -> tuple[dict[str, Any], Optional[dict[str, Any]]]:
        target = self.item_repo.get_by_id(item_id)
        if not target:
            raise NotFoundError("Item not found or has already been recovered and removed.")
        if target.get("status") == "recovered":
            raise ConflictError("Item is already marked as recovered.")

        lost_item = self.item_repo.get_by_id(lost_item_id) if lost_item_id else None

        if actor and role not in ("investigator", "admin"):
            target_entity = ItemEntity.from_record(target)
            lost_entity = ItemEntity.from_record(lost_item) if lost_item else None
            if not (target_entity.is_owned_by(actor) or (lost_entity and lost_entity.is_owned_by(actor))):
                raise ForbiddenError("You are not authorized to confirm recovery for this item.")

        if require_verified_review and lost_item_id and self.workflow_repo:
            review = self.workflow_repo.get_match_review(lost_item_id, item_id)
            if not review or review.get("verification_status") != "verified":
                raise ConflictError(
                    "Recovery cannot be confirmed until ownership verification is verified."
                )
        return target, lost_item

    def _rollback_recovery_state(
        self,
        *,
        item_id: str,
        prior_target_state: dict[str, Any],
        lost_item: Optional[dict[str, Any]],
        prior_lost_state: Optional[dict[str, Any]],
        review_snapshot: Optional[dict[str, Any]],
    ) -> None:
        try:
            self.item_repo.update(item_id, prior_target_state)
            if prior_lost_state and lost_item:
                self.item_repo.update(lost_item["id"], prior_lost_state)
            if self.workflow_repo and review_snapshot and lost_item:
                self.workflow_repo.upsert_match_review(
                    str(lost_item["id"]),
                    item_id,
                    {
                        "similarity_score": review_snapshot.get("similarity_score"),
                        "review_status": review_snapshot.get("review_status", "approved"),
                        "verification_status": review_snapshot.get("verification_status", "verified"),
                        "reviewed_by": review_snapshot.get("reviewed_by"),
                        "notes": review_snapshot.get("notes"),
                    },
                )
        except (AppError, requests.RequestException) as rollback_exc:
            logger.error("Rollback failed after recovery cleanup error: %s", rollback_exc)

    def _cleanup_unreferenced_storage(self, image_urls: list[str]) -> None:
        if not self.storage_repo:
            return
        for img_url in set(image_urls):
            try:
                if not self.item_repo.is_image_referenced(img_url):
                    self.storage_repo.delete_image_by_url(img_url)
            except (AppError, requests.RequestException) as exc:
                logger.warning("Storage cleanup skipped for %s: %s", img_url, exc)

    def _record_minimal_recovery(
        self,
        *,
        target: dict[str, Any],
        lost_item: Optional[dict[str, Any]],
        recovered_at: str,
        role: str,
        actor_id: str,
    ) -> tuple[str, Optional[dict[str, Any]]]:
        recovery_ref = f"REC-{uuid.uuid4().hex[:8].upper()}"
        if not self.workflow_repo:
            return recovery_ref, None

        source = lost_item or target
        non_sensitive_title = source.get("title") or target.get("title") or "Recovered Item"
        non_sensitive_category = source.get("category") or target.get("category")
        recovery_record = self.workflow_repo.create_recovery_record(
            {
                "recovery_ref": recovery_ref,
                "item_title": non_sensitive_title,
                "item_category": non_sensitive_category,
                "item_type": source.get("item_type", "lost"),
                "recovered_at": recovered_at,
                "recovery_status": "RETURNED_TO_OWNER",
                "handover_confirmed": True,
            }
        )
        self.workflow_repo.log_audit(
            actor_role=role,
            actor_id=actor_id,
            action="confirm_recovery",
            target_type="recovery_record",
            target_id=recovery_ref,
            summary=(
                f"Confirmed handover ({recovery_ref}) for '{non_sensitive_title}' and "
                "removed active listings."
            ),
        )
        return recovery_ref, recovery_record

    def confirm_recovery(
        self,
        item_id: str,
        *,
        lost_item_id: Optional[str] = None,
        handover_notes: Optional[str] = None,
        role: str = "student",
        actor_id: str = "user",
        actor: Optional[dict[str, Any]] = None,
        require_verified_review: bool = False,
    ) -> dict[str, Any]:
        """Confirm verified handover, atomically remove active reports/links, and store minimal recovery proof."""
        target, lost_item = self._authorize_and_validate(
            item_id=item_id,
            lost_item_id=lost_item_id,
            role=role,
            actor=actor,
            require_verified_review=require_verified_review,
        )

        cleanup_ids = [str(item_id)]
        if lost_item and str(lost_item.get("id")) != str(item_id):
            cleanup_ids.append(str(lost_item["id"]))

        with _IN_FLIGHT_LOCK:
            if any(cid in _IN_FLIGHT_IDS for cid in cleanup_ids):
                raise ConflictError("Recovery is already being processed for this item.")
            _IN_FLIGHT_IDS.update(cleanup_ids)

        try:
            t0 = perf_counter()
            supervised = requires_supervised_handover(target) or (
                lost_item is not None and requires_supervised_handover(lost_item)
            )
            handover_guidance = (
                "Valuable item policy: complete handover in person at the Campus Security / Lost & Found Desk "
                "with photo ID confirmation."
                if supervised
                else "Confirm pickup at a staffed campus point and verify item condition upon handover."
            )
            recovered_at = datetime.now(timezone.utc).isoformat()

            prior_target_state = {
                "status": target.get("status", "open"),
                "workflow_status": target.get("workflow_status") or "reported",
            }
            prior_lost_state = (
                {
                    "status": lost_item.get("status", "open"),
                    "workflow_status": lost_item.get("workflow_status") or "reported",
                }
                if lost_item and str(lost_item.get("id")) != str(item_id)
                else None
            )

            target_wf = "recovered" if target.get("item_type") == "lost" else "returned_to_owner"
            updated_rows = self.item_repo.update(
                item_id, {"status": "recovered", "workflow_status": target_wf}
            )
            if not updated_rows:
                raise NotFoundError("Item not found")
            item_response_payload = ItemEntity.from_record(updated_rows[0]).to_public_dict()

            updated_lost = None
            if lost_item and str(lost_item.get("id")) != str(item_id) and lost_item.get("status") != "recovered":
                patched_lost = self.item_repo.update(
                    lost_item["id"], {"status": "recovered", "workflow_status": "recovered"}
                )
                if patched_lost:
                    updated_lost = ItemEntity.from_record(patched_lost[0]).to_public_dict()

            image_urls = [
                url
                for url in (target.get("image_url"), lost_item.get("image_url") if lost_item else None)
                if url
            ]
            review_snapshot = (
                dict(self.workflow_repo.get_match_review(lost_item_id, item_id) or {})
                if self.workflow_repo and lost_item_id
                else None
            )

            try:
                if self.workflow_repo:
                    self.workflow_repo.delete_notifications_for_items(cleanup_ids)
                    self.workflow_repo.delete_reviews_for_items(cleanup_ids)
                deleted_ids = self.item_repo.delete_items(cleanup_ids)
            except Exception as exc:
                logger.exception("Recovery cleanup failed; rolling back state: %s", exc)
                self._rollback_recovery_state(
                    item_id=item_id,
                    prior_target_state=prior_target_state,
                    lost_item=lost_item,
                    prior_lost_state=prior_lost_state,
                    review_snapshot=review_snapshot,
                )
                raise

            self._cleanup_unreferenced_storage(image_urls)
            recovery_ref, recovery_record = self._record_minimal_recovery(
                target=target,
                lost_item=lost_item,
                recovered_at=recovered_at,
                role=role,
                actor_id=actor_id,
            )
            elapsed_ms = round((perf_counter() - t0) * 1000, 1)

            response: dict[str, Any] = {
                "status": "recovered",
                "item": item_response_payload,
                "lost_item": updated_lost,
                "requires_supervised_handover": supervised,
                "handover_guidance": handover_guidance,
                "recovered_at": recovered_at,
                "cleaned_up": True,
                "removed_item_ids": deleted_ids,
                "recovery_record": recovery_record,
                "message": (
                    "Item successfully returned to its rightful owner. "
                    "The recovered report has been removed from active listings."
                ),
            }
            if role in ("investigator", "admin"):
                response["agent_trace"] = [
                    {
                        "agent": self.agent_name,
                        "status": "completed",
                        "duration_ms": elapsed_ms,
                        "summary": f"Confirmed handover ({recovery_ref}) and cleaned up active listings.",
                    }
                ]
            return response
        finally:
            with _IN_FLIGHT_LOCK:
                _IN_FLIGHT_IDS.difference_update(cleanup_ids)
