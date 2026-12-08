import logging
from typing import Any, Optional

import requests

from app.ai.match_scorer import MatchScorer
from app.core.exceptions import AppError
from app.repositories.item_repository import ItemRepository
from app.repositories.workflow_repository import WorkflowRepository
from app.services.communication_service import CommunicationService
from app.utils.helpers import classify_confidence_tier

logger = logging.getLogger(__name__)


class InvestigationAutomationService:
    """Automatically runs AI matching and consented notifications when reports are submitted."""

    MATCH_THRESHOLD = 25.0
    TOP_CANDIDATES_LIMIT = 5

    def __init__(
        self,
        item_repo: ItemRepository,
        workflow_repo: WorkflowRepository,
        match_scorer: MatchScorer,
        communication_service: Optional[CommunicationService] = None,
    ) -> None:
        self.item_repo = item_repo
        self.workflow_repo = workflow_repo
        self.match_scorer = match_scorer
        self.communication_service = communication_service

    def _score_counter_candidates(
        self, source_item: dict[str, Any], candidates: list[dict[str, Any]]
    ) -> list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]]:
        source_type = source_item.get("item_type")
        scored_pairs: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]] = []
        for other in candidates:
            lost_row = source_item if source_type == "lost" else other
            found_row = other if source_type == "lost" else source_item
            scored = self.match_scorer.score_candidate(lost_row, found_row)
            if scored["score"] >= self.MATCH_THRESHOLD:
                scored_pairs.append((lost_row, found_row, scored))
        scored_pairs.sort(key=lambda pair: pair[2]["score"], reverse=True)
        return scored_pairs[: self.TOP_CANDIDATES_LIMIT]

    def _notify_pair_safely(self, lost_id: str, found_id: str) -> None:
        if not self.communication_service:
            return
        try:
            self.communication_service.notify_potential_match_automated(lost_id, found_id)
        except (AppError, requests.RequestException) as exc:
            logger.warning("Automated notification failed for (%s, %s): %s", lost_id, found_id, exc)

    def _persist_match_pair(
        self, lost_row: dict[str, Any], found_row: dict[str, Any], scored: dict[str, Any]
    ) -> dict[str, Any]:
        lost_id = str(lost_row["id"])
        found_id = str(found_row["id"])
        existing = self.workflow_repo.get_match_review(lost_id, found_id)

        # Preserve any prior investigator decision or ownership verification state
        preserved_review = existing.get("review_status", "pending") if existing else "pending"
        preserved_verify = existing.get("verification_status", "not_started") if existing else "not_started"

        review = self.workflow_repo.upsert_match_review(
            lost_id,
            found_id,
            {
                "similarity_score": scored["score"],
                "review_status": preserved_review,
                "verification_status": preserved_verify,
            },
        )
        if preserved_review != "rejected":
            if lost_row.get("status") == "open":
                self.item_repo.update(lost_id, {"workflow_status": "possible_match_found"})
            if found_row.get("status") == "open":
                self.item_repo.update(found_id, {"workflow_status": "potential_owner_found"})
            self._notify_pair_safely(lost_id, found_id)

        return {
            "match_id": str(review.get("id") or f"{lost_id}:{found_id}"),
            "lost_item_id": lost_id,
            "found_item_id": found_id,
            "confidence_tier": classify_confidence_tier(scored["score"]),
            "explanation": scored.get("human_explanation") or "",
        }

    def investigate_item(self, source_item: dict[str, Any]) -> dict[str, Any]:
        """Compare a lost or found item against opposite active items, persist matches, and notify safely."""
        if not source_item or not source_item.get("id"):
            return {"evaluated": 0, "matches_identified": 0, "status": "skipped"}

        source_id = str(source_item["id"])
        source_type = source_item.get("item_type")
        if source_type not in ("lost", "found"):
            return {"evaluated": 0, "matches_identified": 0, "status": "skipped"}

        counter_type = "found" if source_type == "lost" else "lost"
        all_counter = self.item_repo.list_items(item_type=counter_type, limit=150)
        candidates = [
            c for c in all_counter if c.get("status") != "recovered" and str(c.get("id")) != source_id
        ]

        top_pairs = self._score_counter_candidates(source_item, candidates)
        persisted_matches = [
            self._persist_match_pair(lost_row, found_row, scored)
            for lost_row, found_row, scored in top_pairs
        ]

        if not top_pairs and source_item.get("status") == "open":
            next_wf = "searching" if source_type == "lost" else "under_investigation"
            self.item_repo.update(source_id, {"workflow_status": next_wf})

        self.workflow_repo.log_audit(
            actor_role="system",
            actor_id="automated-investigation",
            action="auto_investigation",
            target_type="item",
            target_id=source_id,
            summary=(
                f"Evaluated {len(candidates)} candidate report(s) for {source_type} item "
                f"'{source_item.get('title')}' and identified {len(top_pairs)} potential match(es)."
            ),
        )

        return {
            "item_id": source_id,
            "evaluated": len(candidates),
            "matches_identified": len(top_pairs),
            "matches": persisted_matches,
            "status": "completed",
        }
