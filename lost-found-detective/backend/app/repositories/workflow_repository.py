from datetime import datetime, timezone
from typing import Any, Optional

from app.core.supabase import SupabaseClient

from .base import SupabaseFallbackMixin
from .local_aux_store import LocalAuxStore


class WorkflowRepository(SupabaseFallbackMixin):
    """Data access layer for `match_reviews`, `notifications`, `audit_logs`, and `recovery_records`."""

    def __init__(
        self, client: SupabaseClient, aux_store: Optional[LocalAuxStore] = None
    ) -> None:
        self.client = client
        self.aux_store = aux_store or LocalAuxStore()

    def upsert_match_review(
        self, lost_item_id: str, found_item_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Insert or update a match review keyed by (lost_item_id, found_item_id)."""
        now = datetime.now(timezone.utc).isoformat()
        full_payload = {
            "lost_item_id": lost_item_id,
            "found_item_id": found_item_id,
            "updated_at": now,
            **payload,
        }
        rows = self._supabase_post(
            "match_reviews",
            full_payload,
            path_suffix="?on_conflict=lost_item_id,found_item_id",
            prefer="resolution=merge-duplicates,return=representation",
        )
        if rows:
            return rows[0]
        return self.aux_store.upsert_review(lost_item_id, found_item_id, full_payload)

    def get_match_review(
        self, lost_item_id: str, found_item_id: str
    ) -> Optional[dict[str, Any]]:
        """Fetch an existing match review for a lost/found pair, if present."""
        rows = self._supabase_get(
            "match_reviews",
            {
                "lost_item_id": f"eq.{lost_item_id}",
                "found_item_id": f"eq.{found_item_id}",
                "select": "*",
                "limit": "1",
            },
        )
        if rows:
            return rows[0]
        return self.aux_store.get_review(lost_item_id, found_item_id)

    def list_match_reviews(self) -> list[dict[str, Any]]:
        """Return match review records ordered by most recently updated."""
        rows = self._supabase_get(
            "match_reviews", {"select": "*", "order": "updated_at.desc", "limit": "200"}
        )
        if rows is not None:
            return rows
        return self.aux_store.list_reviews()

    def create_notification(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Persist a notification delivery log entry."""
        now = datetime.now(timezone.utc).isoformat()
        full_payload = {"created_at": now, **payload}
        rows = self._supabase_post("notifications", full_payload)
        if rows:
            return rows[0]
        return self.aux_store.insert_notification(full_payload)

    def list_notifications(self, match_id: Optional[str] = None) -> list[dict[str, Any]]:
        """List notification delivery logs, optionally filtered by match_id."""
        params: dict[str, Any] = {
            "select": "*",
            "order": "created_at.desc",
            "limit": "100",
        }
        if match_id:
            params["match_id"] = f"eq.{match_id}"
        rows = self._supabase_get("notifications", params)
        if rows is not None:
            return rows
        return self.aux_store.list_notifications(match_id=match_id)

    def log_audit(
        self,
        *,
        actor_role: str,
        actor_id: str,
        action: str,
        target_type: str,
        target_id: str,
        summary: str,
    ) -> dict[str, Any]:
        """Append an audit log record."""
        now = datetime.now(timezone.utc).isoformat()
        payload = {
            "actor_role": actor_role,
            "actor_id": actor_id,
            "action": action,
            "target_type": target_type,
            "target_id": target_id,
            "summary": summary,
            "created_at": now,
        }
        rows = self._supabase_post("audit_logs", payload)
        if rows:
            return rows[0]
        return self.aux_store.insert_audit(payload)

    def list_audits(self, limit: int = 30) -> list[dict[str, Any]]:
        """Return recent audit log records."""
        rows = self._supabase_get(
            "audit_logs", {"select": "*", "order": "created_at.desc", "limit": str(limit)}
        )
        if rows is not None:
            return rows
        return self.aux_store.list_audits(limit=limit)

    def delete_reviews_for_items(self, item_ids: list[str]) -> None:
        """Remove all match reviews referencing any of the supplied item IDs."""
        clean_ids = [str(i).strip() for i in item_ids if i]
        if not clean_ids:
            return
        joined = ",".join(clean_ids)
        self._supabase_delete(
            "match_reviews",
            {"or": f"(lost_item_id.in.({joined}),found_item_id.in.({joined}))"},
        )
        self.aux_store.delete_reviews_for_items(clean_ids)

    def delete_notifications_for_items(self, item_ids: list[str]) -> None:
        """Remove notification history entries referencing any of the supplied item IDs."""
        clean_ids = [str(i).strip() for i in item_ids if i]
        if not clean_ids:
            return
        joined = ",".join(clean_ids)
        self._supabase_delete(
            "notifications",
            {"or": f"(lost_item_id.in.({joined}),found_item_id.in.({joined}))"},
        )
        self.aux_store.delete_notifications_for_items(clean_ids)

    def create_recovery_record(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Persist a minimal privacy-preserving recovery ledger entry."""
        rows = self._supabase_post("recovery_records", payload)
        if rows:
            return rows[0]
        return self.aux_store.insert_recovery_record(payload)

    def list_recovery_records(self, limit: int = 50) -> list[dict[str, Any]]:
        """Return completed recovery ledger entries ordered newest first."""
        rows = self._supabase_get(
            "recovery_records",
            {"select": "*", "order": "recovered_at.desc", "limit": str(limit)},
        )
        if rows is not None:
            return rows
        return self.aux_store.list_recovery_records(limit=limit)
