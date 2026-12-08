from typing import Any

from app.ai.clue_verifier import ClueVerifier
from app.ai.match_scorer import MatchScorer
from app.models.item import ItemEntity
from app.repositories.item_repository import ItemRepository
from app.repositories.workflow_repository import WorkflowRepository


class StudentService:
    """Provides strictly scoped student dashboard statistics and investigator-approved matches."""

    def __init__(
        self,
        item_repo: ItemRepository,
        workflow_repo: WorkflowRepository,
        match_scorer: MatchScorer,
        clue_verifier: ClueVerifier,
    ) -> None:
        self.item_repo = item_repo
        self.workflow_repo = workflow_repo
        self.match_scorer = match_scorer
        self.clue_verifier = clue_verifier

    def _student_items(self, actor: dict[str, Any]) -> list[ItemEntity]:
        rows = self.item_repo.list_items(limit=200)
        entities = [ItemEntity.from_record(r) for r in rows]
        return [e for e in entities if e.is_owned_by(actor)]

    def _permitted_finder_contact(self, found_entity: ItemEntity) -> dict[str, Any]:
        """Expose finder contact info ONLY when consent was granted; never expose private clues."""
        if not found_entity.contact_consent:
            return {
                "contact_shared": False,
                "finder_name": found_entity.reporter_name or "Campus Finder",
                "finder_email": None,
                "finder_phone": None,
                "preferred_channel": None,
                "note": "Finder chose campus staff coordination instead of direct contact sharing.",
            }

        pref = found_entity.preferred_channel or "email"
        email = found_entity.reporter_email if pref in ("email", "both") or not found_entity.reporter_phone else None
        phone = found_entity.reporter_phone if pref in ("whatsapp", "both") or not found_entity.reporter_email else None
        return {
            "contact_shared": bool(email or phone),
            "finder_name": found_entity.reporter_name or "Campus Finder",
            "finder_email": email,
            "finder_phone": phone,
            "preferred_channel": pref,
            "note": None if (email or phone) else "No direct contact channel provided; coordinate via Campus Desk.",
        }

    def get_dashboard(self, actor: dict[str, Any]) -> dict[str, Any]:
        mine = self._student_items(actor)
        my_lost = [x for x in mine if x.item_type == "lost"]
        my_found = [x for x in mine if x.item_type == "found"]
        my_lost_ids = {str(x.id) for x in my_lost}

        reviews = self.workflow_repo.list_match_reviews()
        approved_for_me = [
            r
            for r in reviews
            if str(r.get("lost_item_id")) in my_lost_ids
            and r.get("review_status") == "approved"
        ]
        recovered_count = sum(1 for x in mine if x.status == "recovered")

        activity = []
        for ent in mine[:8]:
            pub = ent.to_public_dict()
            activity.append(
                {
                    "id": ent.id,
                    "type": ent.item_type,
                    "title": ent.title,
                    "location": ent.location,
                    "status_label": pub["status_label"],
                    "timestamp": ent.created_at or ent.reported_at,
                }
            )

        return {
            "stats": {
                "my_lost_reports": len(my_lost),
                "my_found_reports": len(my_found),
                "possible_matches": len(approved_for_me),
                "items_recovered": recovered_count,
            },
            "recent_activity": activity,
        }

    def list_approved_matches(self, actor: dict[str, Any]) -> list[dict[str, Any]]:
        mine = self._student_items(actor)
        my_lost_map = {str(x.id): x for x in mine if x.item_type == "lost"}
        if not my_lost_map:
            return []

        reviews = self.workflow_repo.list_match_reviews()
        approved = [
            r
            for r in reviews
            if str(r.get("lost_item_id")) in my_lost_map
            and r.get("review_status") == "approved"
        ]

        results = []
        for rev in approved:
            lost_ent = my_lost_map.get(str(rev.get("lost_item_id")))
            found_row = self.item_repo.get_by_id(str(rev.get("found_item_id")))
            if not lost_ent or not found_row:
                continue
            found_ent = ItemEntity.from_record(found_row)

            # Recompute student-safe plain-English explanation from actual evidence (no scores/weights/Hamming/agents)
            scored = self.match_scorer.score_candidate(
                lost_ent.to_public_dict(), found_ent.to_public_dict()
            )
            results.append(
                {
                    "match_id": str(rev.get("id") or f"{lost_ent.id}:{found_ent.id}"),
                    "lost_item": lost_ent.to_public_dict(),
                    "found_item": found_ent.to_public_dict(),
                    "why_it_matches": scored["why_it_matches"],
                    "verification_status": rev.get("verification_status", "not_started"),
                    "challenge_prompt": self.clue_verifier.build_challenge(found_row),
                    "finder_contact": self._permitted_finder_contact(found_ent),
                    "disclaimer": scored["disclaimer"],
                    "updated_at": rev.get("updated_at") or rev.get("created_at"),
                }
            )
        return results
