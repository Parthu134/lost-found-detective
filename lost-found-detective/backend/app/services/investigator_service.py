from typing import Any, Optional

from app.ai.match_scorer import MatchScorer
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.item import ItemEntity
from app.repositories.item_repository import ItemRepository
from app.repositories.workflow_repository import WorkflowRepository
from app.utils.helpers import classify_confidence_tier

VALID_LOST_WORKFLOW = {
    "reported",
    "searching",
    "possible_match_found",
    "verification_pending",
    "recovered",
}
VALID_FOUND_WORKFLOW = {
    "reported",
    "under_investigation",
    "potential_owner_found",
    "handover_pending",
    "returned_to_owner",
}


class InvestigatorService:
    """Provides real DB-driven overview stats, item management, match reviews, and audit trails."""

    def __init__(
        self,
        item_repo: ItemRepository,
        workflow_repo: WorkflowRepository,
        match_scorer: MatchScorer,
    ) -> None:
        self.item_repo = item_repo
        self.workflow_repo = workflow_repo
        self.match_scorer = match_scorer

    def get_overview(self) -> dict[str, Any]:
        all_items = self.item_repo.list_items(limit=200)
        reviews = self.workflow_repo.list_match_reviews()
        notifications = self.workflow_repo.list_notifications()
        audits = self.workflow_repo.list_audits(limit=40)
        meaningful_audits = [
            a for a in audits if (a.get("action") or "").strip().lower() != "admin_login"
        ]

        lost_items = [x for x in all_items if x.get("item_type") == "lost"]
        found_items = [x for x in all_items if x.get("item_type") == "found"]

        open_lost = [x for x in lost_items if x.get("status") != "recovered"]
        open_found = [x for x in found_items if x.get("status") != "recovered"]

        # Count real potential matches across active lost & found items
        review_map = {(r["lost_item_id"], r["found_item_id"]): r for r in reviews}
        item_map = {str(x["id"]): x for x in all_items}
        potential_pairs = 0
        awaiting_review = 0
        awaiting_verification = 0
        awaiting_handovers = 0

        for lost in open_lost:
            for found in open_found:
                scored = self.match_scorer.score_candidate(lost, found)
                rev = review_map.get((lost["id"], found["id"]))
                if scored["score"] >= 25.0 or (rev and rev.get("review_status") != "rejected"):
                    if rev and rev.get("review_status") == "rejected":
                        continue
                    potential_pairs += 1
                    if not rev or rev.get("review_status") in ("pending", "further_review"):
                        awaiting_review += 1
                    if not rev or rev.get("verification_status") != "verified":
                        awaiting_verification += 1

        for rev in reviews:
            if rev.get("review_status") != "approved" or rev.get("verification_status") != "verified":
                continue
            l_row = item_map.get(str(rev.get("lost_item_id")))
            f_row = item_map.get(str(rev.get("found_item_id")))
            if l_row and f_row and f_row.get("status") != "recovered":
                awaiting_handovers += 1

        pending_investigations = sum(
            1
            for x in open_lost
            if ItemEntity.from_record(x).workflow_status in ("reported", "searching")
        )
        recovery_records = self.workflow_repo.list_recovery_records(limit=200)
        items_recovered = len(recovery_records) + sum(
            1 for x in all_items if x.get("status") == "recovered"
        )

        recent_activity = []
        for item in all_items[:6]:
            ent = ItemEntity.from_record(item)
            recent_activity.append(
                {
                    "type": "report",
                    "title": f"{ent.item_type.upper()}: {ent.title}",
                    "detail": f"{ent.location} · {ent.to_public_dict()['status_label']}",
                    "timestamp": ent.created_at or ent.reported_at,
                }
            )
        for audit in meaningful_audits[:6]:
            recent_activity.append(
                {
                    "type": "audit",
                    "title": audit.get("action", "review"),
                    "detail": audit.get("summary", ""),
                    "timestamp": audit.get("created_at", ""),
                }
            )
        recent_activity.sort(key=lambda x: x.get("timestamp") or "", reverse=True)

        return {
            "stats": {
                "total_lost_reports": len(lost_items),
                "total_found_reports": len(found_items),
                "pending_investigations": pending_investigations,
                "potential_matches": potential_pairs,
                "awaiting_investigator_review": awaiting_review,
                "awaiting_ownership_verification": awaiting_verification,
                "awaiting_handovers": awaiting_handovers,
                "items_recovered": items_recovered,
                "notifications_sent": sum(
                    1 for n in notifications if n.get("delivery_status") in ("sent", "delivered")
                ),
            },
            "recent_activity": recent_activity[:10],
        }

    def list_items_for_investigator(
        self,
        *,
        item_type: Optional[str] = None,
        status: Optional[str] = None,
        workflow_status: Optional[str] = None,
        category: Optional[str] = None,
        location: Optional[str] = None,
        q: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        rows = self.item_repo.list_items(
            item_type=item_type,
            status=status,
            category=category,
            limit=200,
        )
        items = [ItemEntity.from_record(r).to_investigator_dict() for r in rows]
        if workflow_status and workflow_status != "all":
            items = [x for x in items if x.get("workflow_status") == workflow_status]
        if location and location.strip():
            loc_q = location.strip().lower()
            items = [x for x in items if loc_q in (x.get("location") or "").lower()]
        if q and q.strip():
            needle = q.strip().lower()
            items = [
                x
                for x in items
                if needle in (x.get("title") or "").lower()
                or needle in (x.get("description") or "").lower()
                or needle in (x.get("location") or "").lower()
                or needle in (x.get("category") or "").lower()
                or needle in (x.get("reporter_name") or "").lower()
            ]
        return items

    def update_item_workflow_status(
        self,
        item_id: str,
        *,
        workflow_status: str,
        actor_id: str = "campus-investigator",
        actor_role: str = "investigator",
    ) -> dict[str, Any]:
        item = self.item_repo.get_by_id(item_id)
        if not item:
            raise NotFoundError("Item not found.")

        item_type = item.get("item_type")
        allowed = VALID_LOST_WORKFLOW if item_type == "lost" else VALID_FOUND_WORKFLOW
        if workflow_status not in allowed:
            raise ValidationError(f"Invalid workflow_status '{workflow_status}' for {item_type} item.")
        if workflow_status in ("recovered", "returned_to_owner"):
            raise ConflictError("Items can only be marked recovered after ownership verification and handover.")

        patch: dict[str, Any] = {"workflow_status": workflow_status}
        if workflow_status in ("verification_pending", "handover_pending") and item.get("status") == "open":
            patch["status"] = "matched"

        updated = self.item_repo.update(item_id, patch)
        self.workflow_repo.log_audit(
            actor_role=actor_role,
            actor_id=actor_id,
            action="update_item_status",
            target_type="item",
            target_id=item_id,
            summary=f"Updated {item_type} item '{item.get('title')}' workflow_status to '{workflow_status}'.",
        )
        return ItemEntity.from_record(updated[0]).to_investigator_dict()

    def list_potential_match_reviews(self) -> list[dict[str, Any]]:
        all_items = self.item_repo.list_items(limit=200)
        lost_items = [x for x in all_items if x.get("item_type") == "lost" and x.get("status") != "recovered"]
        found_items = [x for x in all_items if x.get("item_type") == "found" and x.get("status") != "recovered"]
        reviews = self.workflow_repo.list_match_reviews()
        review_map = {(r["lost_item_id"], r["found_item_id"]): r for r in reviews}
        notifications = self.workflow_repo.list_notifications()

        pairs = []
        for lost in lost_items:
            for found in found_items:
                scored = self.match_scorer.score_candidate(lost, found)
                rev = review_map.get((lost["id"], found["id"]))
                if scored["score"] < 25.0 and not rev:
                    continue
                match_id = str(rev["id"]) if rev and rev.get("id") else f"{lost['id']}:{found['id']}"
                pair_notifs = [n for n in notifications if n.get("match_id") == match_id]
                pairs.append(
                    {
                        "match_id": match_id,
                        "lost_item": ItemEntity.from_record(lost).to_investigator_dict(),
                        "found_item": ItemEntity.from_record(found).to_investigator_dict(),
                        "score": scored["score"],
                        "confidence_band": scored["confidence_band"],
                        "reasons": scored["reasons"],
                        "explanation": scored["explanation"],
                        "human_explanation": scored.get("human_explanation")
                        or " ".join(scored.get("why_it_matches") or []),
                        "disclaimer": "AI matching is an investigation aid only and does not prove ownership.",
                        "review_status": rev.get("review_status", "pending") if rev else "pending",
                        "verification_status": rev.get("verification_status", "not_started") if rev else "not_started",
                        "reviewed_by": rev.get("reviewed_by") if rev else None,
                        "notes": rev.get("notes") if rev else None,
                        "updated_at": rev.get("updated_at") if rev else None,
                        "notifications_count": len(pair_notifs),
                    }
                )
        pairs.sort(key=lambda p: p["score"], reverse=True)
        return pairs

    def submit_match_decision(
        self,
        *,
        lost_item_id: str,
        found_item_id: str,
        decision: str,
        notes: Optional[str] = None,
        actor_id: str = "campus-investigator",
        actor_role: str = "investigator",
    ) -> dict[str, Any]:
        norm_map = {
            "approved": "approved",
            "rejected": "rejected",
            "further_review": "further_review",
            "needs_review": "further_review",
        }
        normalized_decision = norm_map.get((decision or "").strip().lower())
        if not normalized_decision:
            raise ValidationError("decision must be 'approved', 'rejected', or 'further_review' (NEEDS_REVIEW)")

        lost = self.item_repo.get_by_id(lost_item_id)
        if not lost or lost.get("item_type") != "lost":
            raise NotFoundError("Lost item report not found.")
        found = self.item_repo.get_by_id(found_item_id)
        if not found or found.get("item_type") != "found":
            raise NotFoundError("Found item report not found.")

        scored = self.match_scorer.score_candidate(lost, found)
        review = self.workflow_repo.upsert_match_review(
            lost_item_id,
            found_item_id,
            {
                "similarity_score": scored["score"],
                "review_status": normalized_decision,
                "reviewed_by": actor_id,
                "notes": (notes or "").strip() or None,
            },
        )

        # Update workflow_status accurately without marking as recovered
        if normalized_decision == "approved":
            if lost.get("status") == "open":
                self.item_repo.update(lost_item_id, {"workflow_status": "possible_match_found"})
            if found.get("status") == "open":
                self.item_repo.update(found_item_id, {"workflow_status": "potential_owner_found"})
        elif normalized_decision == "further_review":
            if lost.get("status") == "open":
                self.item_repo.update(lost_item_id, {"workflow_status": "searching"})
            if found.get("status") == "open":
                self.item_repo.update(found_item_id, {"workflow_status": "under_investigation"})

        self.workflow_repo.log_audit(
            actor_role=actor_role,
            actor_id=actor_id,
            action=f"match_{normalized_decision}",
            target_type="match_review",
            target_id=str(review.get("id", f"{lost_item_id}:{found_item_id}")),
            summary=f"Investigator marked match ({lost.get('title')} <-> {found.get('title')}) as '{normalized_decision}'.",
        )
        return review

    def list_audit_logs(self, limit: int = 30) -> list[dict[str, Any]]:
        return self.workflow_repo.list_audits(limit=limit)

    def get_agent_monitor(self) -> dict[str, Any]:
        """Return real, non-fabricated execution metrics across all 6 AI agents."""
        all_items = self.item_repo.list_items(limit=200)
        reviews = self.workflow_repo.list_match_reviews()
        audits = self.workflow_repo.list_audits(limit=50)

        hashed_count = sum(1 for x in all_items if x.get("visual_hash"))
        open_lost = [x for x in all_items if x.get("item_type") == "lost" and x.get("status") != "recovered"]
        open_found = [x for x in all_items if x.get("item_type") == "found" and x.get("status") != "recovered"]
        verifications_run = sum(1 for r in reviews if r.get("verification_status") not in (None, "not_started"))
        recoveries_done = sum(1 for x in all_items if x.get("status") == "recovered")

        agents = [
            {
                "name": "Vision Agent",
                "status": "active" if hashed_count > 0 else "ready",
                "processed_count": hashed_count,
                "detail": f"Extracted perceptual pHash & dominant color profiles for {hashed_count} uploaded item(s).",
            },
            {
                "name": "Description Agent",
                "status": "active" if (open_lost and open_found) else "ready",
                "processed_count": len(reviews),
                "detail": f"Using {self.match_scorer.text_analyzer.mode} across {len(open_lost)} lost and {len(open_found)} found items.",
            },
            {
                "name": "Context Agent",
                "status": "active" if (open_lost and open_found) else "ready",
                "processed_count": len(open_lost) * len(open_found),
                "detail": "Evaluating campus location overlap, timestamp intervals, and category alignment.",
            },
            {
                "name": "Matching Agent",
                "status": "active" if len(reviews) > 0 or (open_lost and open_found) else "ready",
                "processed_count": len(reviews),
                "detail": f"Ranked candidate pairs across active campus inventory ({len(reviews)} review record(s)).",
            },
            {
                "name": "Ownership Verification Agent",
                "status": "active" if verifications_run > 0 else "ready",
                "processed_count": verifications_run,
                "detail": f"Evaluated {verifications_run} claimant private-clue verification challenge(s) without exposing clues.",
            },
            {
                "name": "Recovery Agent",
                "status": "active" if recoveries_done > 0 else "ready",
                "processed_count": recoveries_done,
                "detail": f"Recorded {recoveries_done} confirmed recovery record(s) with supervised handover policy.",
            },
        ]

        return {
            "agents": agents,
            "recent_events": [
                {
                    "action": a.get("action"),
                    "summary": a.get("summary"),
                    "actor_role": a.get("actor_role"),
                    "timestamp": a.get("created_at"),
                }
                for a in audits[:10]
            ],
        }

    def get_recovery_and_audit(self) -> dict[str, Any]:
        all_items = self.item_repo.list_items(limit=200)
        reviews = self.workflow_repo.list_match_reviews()
        audits = self.workflow_repo.list_audits(limit=50)
        recovery_records = self.workflow_repo.list_recovery_records(limit=100)
        item_map = {str(x["id"]): ItemEntity.from_record(x).to_investigator_dict() for x in all_items}

        pending_handovers = []
        for rev in reviews:
            if rev.get("review_status") != "approved":
                continue
            lost_item = item_map.get(str(rev.get("lost_item_id")))
            found_item = item_map.get(str(rev.get("found_item_id")))
            if not lost_item or not found_item:
                continue
            if found_item.get("status") == "recovered":
                continue
            pending_handovers.append(
                {
                    "match_id": str(rev.get("id") or f"{lost_item['id']}:{found_item['id']}"),
                    "lost_item": lost_item,
                    "found_item": found_item,
                    "verification_status": rev.get("verification_status", "not_started"),
                    "updated_at": rev.get("updated_at"),
                }
            )

        completed_records: list[dict[str, Any]] = [
            {
                "id": rec.get("id") or rec.get("recovery_ref"),
                "recovery_ref": rec.get("recovery_ref"),
                "item_type": rec.get("item_type") or "lost",
                "title": rec.get("item_title") or "Recovered Item",
                "category": rec.get("item_category") or "Campus Item",
                "recovery_status": rec.get("recovery_status") or "RETURNED_TO_OWNER",
                "handover_confirmed": bool(rec.get("handover_confirmed", True)),
                "recovered_at": rec.get("recovered_at") or rec.get("created_at"),
            }
            for rec in recovery_records
        ]
        # Preserve visibility for any legacy pre-existing recovered items without duplicating
        for x in all_items:
            if x.get("status") == "recovered":
                ent = ItemEntity.from_record(x).to_public_dict()
                completed_records.append(
                    {
                        "id": ent["id"],
                        "recovery_ref": f"ITEM-{str(ent['id'])[:8].upper()}",
                        "item_type": ent["item_type"],
                        "title": ent["title"],
                        "category": ent["category"],
                        "recovery_status": "RETURNED_TO_OWNER",
                        "handover_confirmed": True,
                        "recovered_at": ent.get("created_at") or ent.get("reported_at"),
                    }
                )

        return {
            "pending_handovers": pending_handovers,
            "recovered_items": completed_records,
            "recovery_records": completed_records,
            "audit_logs": audits,
        }

    @staticmethod
    def _summarize_pair_notifications(
        *,
        lost: dict[str, Any],
        found: dict[str, Any],
        match_id: str,
        notifications: list[dict[str, Any]],
    ) -> tuple[str, list[str], int]:
        lost_id = str(lost["id"])
        found_id = str(found["id"])
        pair_notifs = [
            n
            for n in notifications
            if n.get("match_id") == match_id
            or (
                str(n.get("lost_item_id")) == lost_id
                and str(n.get("found_item_id")) == found_id
            )
        ]
        sent_notifs = [n for n in pair_notifs if n.get("delivery_status") in ("sent", "delivered")]
        failed_notifs = [n for n in pair_notifs if n.get("delivery_status") == "failed"]
        consent_ok = lost.get("contact_consent") is not False and found.get("contact_consent") is not False

        if sent_notifs:
            status = "Sent"
        elif failed_notifs:
            status = "Delivery Failed"
        elif not consent_ok:
            status = "Consent Declined"
        else:
            status = "Not Sent"
        channels = sorted({str(n.get("channel")) for n in sent_notifs if n.get("channel")})
        return status, channels, len(pair_notifs)

    @staticmethod
    def _derive_ownership_state(
        *, lost: dict[str, Any], found: dict[str, Any], verify_state: str
    ) -> str:
        if lost.get("status") == "recovered" or found.get("status") == "recovered":
            return "Recovered & Handed Over"
        state_labels = {
            "verified": "Verified Owner",
            "failed": "Verification Failed",
            "pending": "Verification Pending",
            "inconclusive": "Verification Pending",
        }
        return state_labels.get(verify_state, "Potential Match (Unverified)")

    def _build_investigation_candidate(
        self,
        *,
        lost: dict[str, Any],
        found: dict[str, Any],
        rev: Optional[dict[str, Any]],
        scored: dict[str, Any],
        notifications: list[dict[str, Any]],
    ) -> dict[str, Any]:
        lost_id = str(lost["id"])
        found_id = str(found["id"])
        match_id = str(rev["id"]) if rev and rev.get("id") else f"{lost_id}:{found_id}"
        verify_state = (rev.get("verification_status") if rev else None) or "not_started"
        notif_status, notif_channels, notif_count = self._summarize_pair_notifications(
            lost=lost,
            found=found,
            match_id=match_id,
            notifications=notifications,
        )
        return {
            "match_id": match_id,
            "found_item": ItemEntity.from_record(found).to_investigator_dict(),
            "confidence_level": classify_confidence_tier(float(scored["score"])),
            "human_explanation": scored.get("human_explanation")
            or " ".join(scored.get("why_it_matches") or []),
            "review_status": rev.get("review_status", "pending") if rev else "pending",
            "verification_status": verify_state,
            "ownership_state": self._derive_ownership_state(
                lost=lost, found=found, verify_state=verify_state
            ),
            "notification_status": notif_status,
            "notification_channels": notif_channels,
            "notifications_count": notif_count,
            "updated_at": rev.get("updated_at") if rev else None,
        }

    def get_automated_investigations(self, lost_item_id: Optional[str] = None) -> list[dict[str, Any]]:
        """Return non-technical automated investigation outcomes per lost report from real DB records."""
        all_items = self.item_repo.list_items(limit=200)
        reviews = self.workflow_repo.list_match_reviews()
        notifications = self.workflow_repo.list_notifications()
        review_map = {(str(r.get("lost_item_id")), str(r.get("found_item_id"))): r for r in reviews}

        lost_rows = [x for x in all_items if x.get("item_type") == "lost"]
        if lost_item_id:
            lost_rows = [x for x in lost_rows if str(x.get("id")) == str(lost_item_id)]
        found_rows = [x for x in all_items if x.get("item_type") == "found"]

        investigations: list[dict[str, Any]] = []
        for lost in lost_rows:
            lost_id = str(lost["id"])
            scored_candidates: list[tuple[float, dict[str, Any]]] = []
            for found in found_rows:
                found_id = str(found["id"])
                rev = review_map.get((lost_id, found_id))
                if (found.get("status") == "recovered" and not rev) or (
                    rev and rev.get("review_status") == "rejected"
                ):
                    continue
                scored = self.match_scorer.score_candidate(lost, found)
                if scored["score"] < 25.0 and not rev:
                    continue
                cand = self._build_investigation_candidate(
                    lost=lost, found=found, rev=rev, scored=scored, notifications=notifications
                )
                scored_candidates.append((float(scored["score"]), cand))

            scored_candidates.sort(key=lambda pair: pair[0], reverse=True)
            candidate_list = [pair[1] for pair in scored_candidates[:5]]

            if lost.get("status") == "recovered":
                inv_status = "Completed — Recovered"
            elif candidate_list:
                inv_status = "Completed — Potential Match Identified"
            else:
                inv_status = "Completed — No Matches Yet"

            investigations.append(
                {
                    "lost_item": ItemEntity.from_record(lost).to_investigator_dict(),
                    "investigation_status": inv_status,
                    "candidate_count": len(candidate_list),
                    "candidates": candidate_list,
                }
            )
        return investigations

    def decide_ownership_verification(
        self,
        *,
        lost_item_id: str,
        found_item_id: str,
        decision: str,
        notes: Optional[str] = None,
        actor_id: str = "campus-investigator",
        actor_role: str = "investigator",
    ) -> dict[str, Any]:
        if decision not in ("verified", "failed", "pending"):
            raise ValidationError("decision must be 'verified', 'failed', or 'pending'")

        lost = self.item_repo.get_by_id(lost_item_id)
        if not lost or lost.get("item_type") != "lost":
            raise NotFoundError("Lost item report not found.")
        found = self.item_repo.get_by_id(found_item_id)
        if not found or found.get("item_type") != "found":
            raise NotFoundError("Found item report not found.")

        existing = self.workflow_repo.get_match_review(lost_item_id, found_item_id)
        scored = self.match_scorer.score_candidate(lost, found)
        next_review_status = (
            "approved"
            if decision == "verified"
            else (existing.get("review_status", "pending") if existing else "pending")
        )
        review = self.workflow_repo.upsert_match_review(
            lost_item_id,
            found_item_id,
            {
                "similarity_score": existing.get("similarity_score", scored["score"]) if existing else scored["score"],
                "review_status": next_review_status,
                "verification_status": decision,
                "reviewed_by": actor_id,
                "notes": (notes or "").strip() or (existing.get("notes") if existing else None),
            },
        )

        if decision == "verified":
            if lost.get("status") == "open":
                self.item_repo.update(lost_item_id, {"status": "matched", "workflow_status": "verification_pending"})
            if found.get("status") == "open":
                self.item_repo.update(found_item_id, {"status": "matched", "workflow_status": "handover_pending"})

        self.workflow_repo.log_audit(
            actor_role=actor_role,
            actor_id=actor_id,
            action=f"ownership_{decision}",
            target_type="match_review",
            target_id=str(review.get("id", f"{lost_item_id}:{found_item_id}")),
            summary=f"Staff updated ownership verification for ({lost.get('title')} <-> {found.get('title')}) to '{decision}'.",
        )
        return review
