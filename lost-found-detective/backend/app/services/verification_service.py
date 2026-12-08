from time import perf_counter
from typing import Any, Optional

from app.ai.clue_verifier import ClueVerifier
from app.core.exceptions import ConflictError, NotFoundError
from app.repositories.item_repository import ItemRepository
from app.repositories.workflow_repository import WorkflowRepository


class VerificationService:
    """Coordinates private ownership clue checks and pre-recovery status transitions."""

    def __init__(
        self,
        item_repo: ItemRepository,
        clue_verifier: ClueVerifier,
        workflow_repo: Optional[WorkflowRepository] = None,
    ) -> None:
        self.item_repo = item_repo
        self.clue_verifier = clue_verifier
        self.workflow_repo = workflow_repo

    def verify_claim(
        self,
        *,
        lost_item_id: str,
        found_item_id: str,
        answer: str,
        role: str = "student",
    ) -> dict[str, Any]:
        lost = self.item_repo.get_by_id(lost_item_id)
        if not lost or lost.get("item_type") != "lost":
            raise NotFoundError("Lost report not found")

        found = self.item_repo.get_by_id(found_item_id)
        if not found or found.get("item_type") != "found":
            raise NotFoundError("Found report not found")

        if found.get("status") == "recovered":
            raise ConflictError("This found item has already been marked recovered.")

        t0 = perf_counter()
        result = self.clue_verifier.evaluate(found, answer)
        elapsed_ms = round((perf_counter() - t0) * 1000, 1)

        if result["verified"]:
            if found.get("status") == "open":
                self.item_repo.update(
                    found["id"],
                    {"status": "matched", "workflow_status": "handover_pending"},
                )
            if lost.get("status") == "open":
                self.item_repo.update(
                    lost["id"],
                    {"status": "matched", "workflow_status": "verification_pending"},
                )

        if self.workflow_repo:
            existing = self.workflow_repo.get_match_review(lost_item_id, found_item_id)
            self.workflow_repo.upsert_match_review(
                lost_item_id,
                found_item_id,
                {
                    "review_status": existing.get("review_status", "pending") if existing else "pending",
                    "verification_status": result["state"],
                },
            )
            self.workflow_repo.log_audit(
                actor_role=role,
                actor_id="claimant" if role == "student" else "investigator",
                action="ownership_verification",
                target_type="match_review",
                target_id=f"{lost_item_id}:{found_item_id}",
                summary=f"Ownership verification evaluated with state '{result['state']}'.",
            )

        if role not in ("investigator", "admin"):
            return {
                "verified": result["verified"],
                "state": result["state"],
                "requires_supervised_handover": result["requires_supervised_handover"],
                "handover_protocol": result["handover_protocol"],
                "challenge_prompt": result["challenge_prompt"],
                "message": result["message"],
            }

        result["agent_trace"] = [
            {
                "agent": self.clue_verifier.agent_name,
                "status": result["state"],
                "duration_ms": elapsed_ms,
                "summary": (
                    f"Evaluated claimant answer against private clue -> "
                    f"state='{result['state']}' ({result['confidence']}%)."
                ),
            }
        ]
        return result
