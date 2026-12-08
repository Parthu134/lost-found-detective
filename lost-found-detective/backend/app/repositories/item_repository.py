import logging
from typing import Any, Optional

import requests

from app.core.exceptions import AppError, DatabaseError, ValidationError
from app.core.supabase import SupabaseClient

from .local_aux_store import LocalAuxStore

logger = logging.getLogger(__name__)

_EXTENDED_ITEM_KEYS = {
    "user_id",
    "reporter_id",
    "reporter_student_key",
    "reporter_name",
    "reporter_email",
    "reporter_phone",
    "preferred_channel",
    "contact_consent",
    "workflow_status",
}


class ItemRepository:
    """Data access layer for the Supabase `items` table with schema-safe metadata fallback."""

    def __init__(
        self, client: SupabaseClient, aux_store: Optional[LocalAuxStore] = None
    ) -> None:
        self.client = client
        self.aux_store = aux_store or LocalAuxStore()

    def _merge_meta(self, row: dict[str, Any]) -> dict[str, Any]:
        item_id = row.get("id")
        if not item_id:
            return row
        meta = self.aux_store.get_item_meta(str(item_id))
        if not meta:
            return row
        merged = dict(row)
        for k, v in meta.items():
            if merged.get(k) is None:
                merged[k] = v
        return merged

    def _merge_list_meta(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        all_meta = self.aux_store.get_all_item_meta()
        out = []
        for row in rows:
            meta = all_meta.get(str(row.get("id")))
            if not meta:
                out.append(row)
                continue
            merged = dict(row)
            for k, v in meta.items():
                if merged.get(k) is None:
                    merged[k] = v
            out.append(merged)
        return out

    def ping(self) -> tuple[bool, Optional[str]]:
        try:
            r = self.client.get(
                "/rest/v1/items",
                params={"select": "id", "limit": "1"},
                timeout=10,
            )
            if r.ok:
                return True, None
            return False, f"HTTP {r.status_code}"
        except requests.RequestException:
            return False, "Unreachable"

    def list_items(
        self,
        *,
        item_type: Optional[str] = None,
        status: Optional[str] = None,
        category: Optional[str] = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "select": "*",
            "order": "created_at.desc",
            "limit": str(limit),
        }
        if item_type in ("lost", "found"):
            params["item_type"] = f"eq.{item_type}"
        if status in ("open", "matched", "recovered"):
            params["status"] = f"eq.{status}"
        if category and category.lower() != "all":
            params["category"] = f"eq.{category}"
        return self._merge_list_meta(self._get(params))

    def get_by_id(self, item_id: str) -> Optional[dict[str, Any]]:
        clean_id = (item_id or "").strip()
        if not clean_id:
            raise ValidationError("Lost item ID is required.")
        try:
            rows = self._get({"id": f"eq.{clean_id}", "select": "*", "limit": "1"})
        except AppError as exc:
            if exc.status_code == 400 and "22P02" in str(exc.message):
                raise ValidationError("Invalid item report ID format.") from exc
            raise
        return self._merge_meta(rows[0]) if rows else None

    def list_active_found_items(self, limit: int = 100) -> list[dict[str, Any]]:
        rows = self._get(
            {
                "item_type": "eq.found",
                "status": "neq.recovered",
                "select": "*",
                "order": "created_at.desc",
                "limit": str(limit),
            }
        )
        return self._merge_list_meta(rows)

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        ext_meta = {k: payload[k] for k in _EXTENDED_ITEM_KEYS if k in payload and payload[k] is not None}
        core_payload = {k: v for k, v in payload.items() if k not in _EXTENDED_ITEM_KEYS}

        try:
            r = self.client.post(
                "/rest/v1/items",
                json=payload,
                extra_headers={
                    "Prefer": "return=representation",
                    "Content-Type": "application/json",
                },
                timeout=25,
            )
            if not r.ok and ("PGRST204" in r.text or "column" in r.text.lower()):
                r = self.client.post(
                    "/rest/v1/items",
                    json=core_payload,
                    extra_headers={
                        "Prefer": "return=representation",
                        "Content-Type": "application/json",
                    },
                    timeout=25,
                )
        except requests.RequestException as exc:
            raise DatabaseError(f"Could not reach Supabase database: {exc}") from exc

        if not r.ok:
            raise AppError(f"Database insert failed: {r.text}", status_code=r.status_code)
        rows = r.json()
        created = rows[0] if rows else {}
        if created.get("id") and ext_meta:
            self.aux_store.save_item_meta(str(created["id"]), ext_meta)
        return self._merge_meta(created)

    def update(self, item_id: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
        ext_meta = {k: payload[k] for k in _EXTENDED_ITEM_KEYS if k in payload}
        core_payload = {k: v for k, v in payload.items() if k not in _EXTENDED_ITEM_KEYS}

        if ext_meta:
            self.aux_store.save_item_meta(str(item_id), ext_meta)

        if not core_payload and ext_meta:
            existing = self.get_by_id(item_id)
            return [existing] if existing else []

        try:
            r = self.client.patch(
                "/rest/v1/items",
                params={"id": f"eq.{item_id}"},
                json=payload,
                extra_headers={
                    "Prefer": "return=representation",
                    "Content-Type": "application/json",
                },
                timeout=25,
            )
            if not r.ok and ("PGRST204" in r.text or "column" in r.text.lower()):
                if not core_payload:
                    existing = self.get_by_id(item_id)
                    return [existing] if existing else []
                r = self.client.patch(
                    "/rest/v1/items",
                    params={"id": f"eq.{item_id}"},
                    json=core_payload,
                    extra_headers={
                        "Prefer": "return=representation",
                        "Content-Type": "application/json",
                    },
                    timeout=25,
                )
        except requests.RequestException as exc:
            raise DatabaseError(f"Could not reach Supabase database: {exc}") from exc

        if not r.ok:
            raise AppError(f"Database update failed: {r.text}", status_code=r.status_code)
        return self._merge_list_meta(r.json())

    def delete_items(self, item_ids: list[str]) -> list[str]:
        clean_ids = [str(i).strip() for i in item_ids if i]
        if not clean_ids:
            return []
        joined = ",".join(clean_ids)
        try:
            r = self.client.delete(
                "/rest/v1/items",
                params={"id": f"in.({joined})"},
                extra_headers={"Prefer": "return=representation"},
                timeout=20,
            )
        except requests.RequestException as exc:
            logger.exception("Supabase item delete failed: %s", exc)
            raise DatabaseError("Unable to remove recovered items from the database.") from exc

        if not r.ok:
            logger.error("Supabase item delete error (%s): %s", r.status_code, r.text[:300])
            raise DatabaseError("Database error while cleaning up recovered reports.")

        self.aux_store.delete_item_meta(clean_ids)
        deleted_rows = r.json() if r.content else []
        return [str(row["id"]) for row in deleted_rows if row.get("id")] or clean_ids

    def is_image_referenced(self, image_url: str, *, exclude_ids: set[str] | None = None) -> bool:
        if not image_url:
            return False
        rows = self._get({"image_url": f"eq.{image_url}", "select": "id", "limit": "5"})
        excluded = exclude_ids or set()
        return any(str(r.get("id")) not in excluded for r in rows)

    def _get(self, params: dict[str, Any]) -> list[dict[str, Any]]:
        try:
            r = self.client.get("/rest/v1/items", params=params, timeout=25)
        except requests.RequestException as exc:
            logger.exception("Supabase read request failed: %s", exc)
            raise DatabaseError("Unable to reach the campus database right now.") from exc

        if not r.ok:
            logger.error("Supabase read failed (%s): %s", r.status_code, r.text[:300])
            if r.status_code == 400 and "22P02" in r.text:
                raise AppError(f"Database read failed (22P02): {r.text}", status_code=400)
            raise DatabaseError("Database query failed while loading campus items.")
        return r.json()
