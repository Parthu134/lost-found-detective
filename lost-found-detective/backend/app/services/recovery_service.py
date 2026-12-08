from datetime import datetime, timezone
from time import perf_counter
from typing import Any, Optional

from app.ai.clue_verifier import requires_supervised_handover
from app.core.exceptions import ConflictError, NotFoundError
from app.models.item import ItemEntity
from app.repositories.item_repository import ItemRepository
from app.repositories.workflow_repository import WorkflowRepository


class RecoveryService:
    """Manages item recovery confirmation, handover guidance, and status updates."""

    agent_name = "Recovery Agent"

    def __init__(
        self,
        item_repo: ItemRepository,
        workflow_repo: Optional[WorkflowRepository] = None,
    ) -> None:
        self.item_repo = item_repo
        self.workflow_repo = workflow_repo

    def confirm_recovery(
        self,
        item_id: str,
        *,
        lost_item_id: Optional[str] = None,
        handover_notes: Optional[str] = None,
        role: str = "student",
        actor_id: str = "user",
        require_verified_review: bool = False,
    ) -> dict[str, Any]:
        target = self.item_repo.get_by_id(item_id)
        if not target:
            raise NotFoundError("Item not found")
        if target.get("status") == "recovered":
            raise ConflictError("Item is already marked as recovered.")

        if require_verified_review and lost_item_id and self.workflow_repo:
            review = self.workflow_repo.get_match_review(lost_item_id, item_id)
            if not review or review.get("verification_status") != "verified":
                raise ConflictError(
                    "Recovery cannot be confirmed until ownership verification is verified."
                )

        lost_item = self.item_repo.get_by_id(lost_item_id) if lost_item_id else None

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

        target_wf = "recovered" if target.get("item_type") == "lost" else "returned_to_owner"
        updated_rows = self.item_repo.update(
            item_id, {"status": "recovered", "workflow_status": target_wf}
        )
        if not updated_rows:
            raise NotFoundError("Item not found")

        updated_lost = None
        if lost_item and lost_item.get("id") != item_id and lost_item.get("status") != "recovered":
            patched_lost = self.item_repo.update(
                lost_item["id"], {"status": "recovered", "workflow_status": "recovered"}
            )
            if patched_lost:
                updated_lost = ItemEntity.from_record(patched_lost[0]).to_public_dict()

        if self.workflow_repo and lost_item_id:
            self.workflow_repo.upsert_match_review(
                lost_item_id,
                item_id,
                {
                    "verification_status": "verified",
                    "handover_scheduled_at": recovered_at,
                    "handover_notes": (handover_notes or "").strip() or None,
                },
            )
            self.workflow_repo.log_audit(
                actor_role=role,
                actor_id=actor_id,
                action="confirm_recovery",
                target_type="item",
                target_id=item_id,
                summary=f"Confirmed recovery for item '{target.get('title')}'.",
            )

        elapsed_ms = round((perf_counter() - t0) * 1000, 1)

        response: dict[str, Any] = {
            "status": "recovered",
            "item": ItemEntity.from_record(updated_rows[0]).to_public_dict(),
            "lost_item": updated_lost,
            "requires_supervised_handover": supervised,
            "handover_guidance": handover_guidance,
            "recovered_at": recovered_at,
        }
        if role in ("investigator", "admin"):
            response["agent_trace"] = [
                {
                    "agent": self.agent_name,
                    "status": "completed",
                    "duration_ms": elapsed_ms,
                    "summary": "Confirmed recovery workflow and generated handover protocol.",
                }
            ]
        return response
