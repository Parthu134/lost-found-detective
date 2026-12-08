from time import perf_counter
from typing import Any

from app.ai.clue_verifier import ClueVerifier
from app.ai.match_scorer import MatchScorer
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.models.item import ItemEntity
from app.repositories.item_repository import ItemRepository


class MatchingService:
    """Orchestrates candidate retrieval, multimodal similarity scoring, and role-scoped results."""

    STUDENT_MIN_SCORE = 22.0

    def __init__(
        self,
        item_repo: ItemRepository,
        match_scorer: MatchScorer,
        clue_verifier: ClueVerifier,
    ) -> None:
        self.item_repo = item_repo
        self.match_scorer = match_scorer
        self.clue_verifier = clue_verifier

    def _evaluate_candidates(
        self, lost_item_id: str
    ) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
        lost_row = self.item_repo.get_by_id(lost_item_id)
        if not lost_row:
            raise NotFoundError("Lost report not found")
        if lost_row.get("item_type") != "lost":
            raise ValidationError("Matches can only be searched from a lost item report.")

        found_rows = self.item_repo.list_active_found_items(limit=100)

        t_start = perf_counter()
        results: list[dict[str, Any]] = []
        for found in found_rows:
            scored = self.match_scorer.score_candidate(lost_row, found)
            candidate_public = ItemEntity.from_record(found).to_public_dict()
            results.append(
                {
                    "item": candidate_public,
                    "score": scored["score"],
                    "confidence_band": scored["confidence_band"],
                    "reasons": scored["reasons"],
                    "explanation": scored["explanation"],
                    "why_it_matches": scored["why_it_matches"],
                    "card_summary": scored["card_summary"],
                    "shared_keywords": scored["shared_keywords"],
                    "disclaimer": scored["disclaimer"],
                    "challenge_prompt": self.clue_verifier.build_challenge(found),
                }
            )

        results.sort(key=lambda x: x["score"], reverse=True)
        top_matches = results[:10]
        total_ms = round((perf_counter() - t_start) * 1000, 1)
        top_score = top_matches[0]["score"] if top_matches else 0.0

        agent_trace = [
            {
                "agent": "Vision Agent",
                "status": "completed",
                "summary": f"Compared perceptual hashes & color profiles across {len(found_rows)} found items.",
            },
            {
                "agent": "Description Agent",
                "status": "completed",
                "summary": (
                    f"Evaluated text similarity using {self.match_scorer.text_analyzer.mode} "
                    "across titles, categories, and descriptions."
                ),
            },
            {
                "agent": "Context Agent",
                "status": "completed",
                "summary": "Scored campus location proximity, time interval, and category alignment.",
            },
            {
                "agent": "Matching Agent",
                "status": "completed",
                "duration_ms": total_ms,
                "summary": f"Ranked {len(top_matches)} candidate matches (top score: {top_score}/100).",
            },
        ]

        return lost_row, found_rows, top_matches, agent_trace

    def find_matches_for_investigator(self, lost_item_id: str) -> dict[str, Any]:
        lost_row, found_rows, top_matches, agent_trace = self._evaluate_candidates(lost_item_id)
        return {
            "lost_item": ItemEntity.from_record(lost_row).to_public_dict(),
            "matches": top_matches,
            "total_evaluated": len(found_rows),
            "agent_trace": agent_trace,
            "disclaimer": (
                "This is an AI-generated potential match. It does not confirm ownership. "
                "Please complete ownership verification before collecting the item."
            ),
        }

    def find_matches_for_student(
        self, lost_item_id: str, *, actor: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        lost_row, _found_rows, top_matches, _trace = self._evaluate_candidates(lost_item_id)
        lost_entity = ItemEntity.from_record(lost_row)
        if actor and (lost_entity.user_id or lost_entity.reporter_student_key):
            if not lost_entity.is_owned_by(actor):
                raise ForbiddenError("You can only view matches for your own lost item reports.")
        lost_public = lost_entity.to_public_dict()

        student_candidates = []
        for match in top_matches:
            if match["score"] < self.STUDENT_MIN_SCORE:
                continue
            student_candidates.append(
                {
                    "item": match["item"],
                    "status_label": "Possible Match",
                    "card_summary": match["card_summary"],
                    "why_it_matches": match["why_it_matches"],
                    "disclaimer": match["disclaimer"],
                    "challenge_prompt": match["challenge_prompt"],
                }
            )

        count = len(student_candidates)
        title_lower = (lost_public.get("title") or "item").strip().lower()
        if count == 0:
            status = "no_matches"
            headline = (
                f"No matching items found yet for your lost {title_lower}. "
                "Check back soon as new campus items are logged."
            )
        elif count == 1:
            status = "matches_found"
            headline = f"Good news! We found 1 item that might match your lost {title_lower}."
        else:
            status = "matches_found"
            headline = f"Good news! We found {count} items that might match your lost {title_lower}."

        return {
            "lost_item": lost_public,
            "status": status,
            "headline": headline,
            "matches": student_candidates,
            "disclaimer": (
                "This is an AI-generated potential match. It does not confirm ownership. "
                "Please complete ownership verification before collecting the item."
            ),
        }
