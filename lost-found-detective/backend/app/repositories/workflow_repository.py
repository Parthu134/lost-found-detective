from datetime import datetime, timezone
import time
from typing import Any, Optional

import requests

from app.core.supabase import SupabaseClient

from .local_aux_store import LocalAuxStore


class WorkflowRepository:
    """Data access layer for `match_reviews`, `notifications`, and `audit_logs`."""

    _missing_until: dict[str, float] = {}

    def __init__(
        self, client: SupabaseClient, aux_store: Optional[LocalAuxStore] = None
    ) -> None:
        self.client = client
        self.aux_store = aux_store or LocalAuxStore()

    def _is_table_missing(self, table: str) -> bool:
        return time.time() < self._missing_until.get(table, 0.0)

    def _mark_table_if_missing(self, table: str, resp: requests.Response) -> None:
        if resp.status_code == 404 and "PGRST205" in resp.text:
            self._missing_until[table] = time.time() + 60.0

    def upsert_match_review(
        self, lost_item_id: str, found_item_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        full_payload = {
            "lost_item_id": lost_item_id,
            "found_item_id": found_item_id,
            "updated_at": now,
            **payload,
        }
        if not self._is_table_missing("match_reviews"):
            try:
                r = self.client.post(
                    "/rest/v1/match_reviews?on_conflict=lost_item_id,found_item_id",
                    json=full_payload,
                    extra_headers={
                        "Prefer": "resolution=merge-duplicates,return=representation",
                        "Content-Type": "application/json",
                    },
                    timeout=8,
                )
                if r.ok:
                    rows = r.json()
                    if rows:
                        return rows[0]
                self._mark_table_if_missing("match_reviews", r)
            except requests.RequestException:
                pass
        return self.aux_store.upsert_review(lost_item_id, found_item_id, full_payload)

    def get_match_review(
        self, lost_item_id: str, found_item_id: str
    ) -> Optional[dict[str, Any]]:
        if not self._is_table_missing("match_reviews"):
            try:
                r = self.client.get(
                    "/rest/v1/match_reviews",
                    params={
                        "lost_item_id": f"eq.{lost_item_id}",
                        "found_item_id": f"eq.{found_item_id}",
                        "select": "*",
                        "limit": "1",
                    },
                    timeout=8,
                )
                if r.ok:
                    rows = r.json()
                    if rows:
                        return rows[0]
                self._mark_table_if_missing("match_reviews", r)
            except requests.RequestException:
                pass
        return self.aux_store.get_review(lost_item_id, found_item_id)

    def list_match_reviews(self) -> list[dict[str, Any]]:
        if not self._is_table_missing("match_reviews"):
            try:
                r = self.client.get(
                    "/rest/v1/match_reviews",
                    params={"select": "*", "order": "updated_at.desc", "limit": "200"},
                    timeout=8,
                )
                if r.ok:
                    return r.json()
                self._mark_table_if_missing("match_reviews", r)
            except requests.RequestException:
                pass
        return self.aux_store.list_reviews()

    def create_notification(self, payload: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        full_payload = {"created_at": now, **payload}
        if not self._is_table_missing("notifications"):
            try:
                r = self.client.post(
                    "/rest/v1/notifications",
                    json=full_payload,
                    extra_headers={
                        "Prefer": "return=representation",
                        "Content-Type": "application/json",
                    },
                    timeout=8,
                )
                if r.ok:
                    rows = r.json()
                    if rows:
                        return rows[0]
                self._mark_table_if_missing("notifications", r)
            except requests.RequestException:
                pass
        return self.aux_store.insert_notification(full_payload)

    def list_notifications(self, match_id: Optional[str] = None) -> list[dict[str, Any]]:
        if not self._is_table_missing("notifications"):
            params: dict[str, Any] = {
                "select": "*",
                "order": "created_at.desc",
                "limit": "100",
            }
            if match_id:
                params["match_id"] = f"eq.{match_id}"
            try:
                r = self.client.get("/rest/v1/notifications", params=params, timeout=8)
                if r.ok:
                    return r.json()
                self._mark_table_if_missing("notifications", r)
            except requests.RequestException:
                pass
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
        if not self._is_table_missing("audit_logs"):
            try:
                r = self.client.post(
                    "/rest/v1/audit_logs",
                    json=payload,
                    extra_headers={
                        "Prefer": "return=representation",
                        "Content-Type": "application/json",
                    },
                    timeout=8,
                )
                if r.ok:
                    rows = r.json()
                    if rows:
                        return rows[0]
                self._mark_table_if_missing("audit_logs", r)
            except requests.RequestException:
                pass
        return self.aux_store.insert_audit(payload)

    def list_audits(self, limit: int = 30) -> list[dict[str, Any]]:
        if not self._is_table_missing("audit_logs"):
            try:
                r = self.client.get(
                    "/rest/v1/audit_logs",
                    params={"select": "*", "order": "created_at.desc", "limit": str(limit)},
                    timeout=8,
                )
                if r.ok:
                    return r.json()
                self._mark_table_if_missing("audit_logs", r)
            except requests.RequestException:
                pass
        return self.aux_store.list_audits(limit=limit)
