import logging
from typing import Any, Optional

import requests

from app.core.supabase import SupabaseClient

from .base import SupabaseFallbackMixin
from .local_aux_store import LocalAuxStore

logger = logging.getLogger(__name__)


class ProfileRepository(SupabaseFallbackMixin):
    """Data access layer for user profiles in Supabase `profiles` with SQLite fallback."""

    _TABLE = "profiles"

    def __init__(
        self, client: SupabaseClient, aux_store: Optional[LocalAuxStore] = None
    ) -> None:
        self.client = client
        self.aux_store = aux_store or LocalAuxStore()

    def upsert_student_profile(
        self, student_key: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Insert or update a student profile while never letting client payloads elevate role."""
        safe_payload = {k: v for k, v in payload.items() if k != "role"}
        existing = self.get_by_student_key(student_key)
        preserved_role = existing.get("role", "student") if existing else "student"
        full_payload = {**safe_payload, "student_key": student_key, "role": preserved_role}
        rows = self._supabase_post(
            self._TABLE,
            full_payload,
            path_suffix="?on_conflict=student_key",
            prefer="resolution=merge-duplicates,return=representation",
        )
        if rows:
            return rows[0]
        return self.aux_store.upsert_profile(student_key, full_payload)

    def upsert_auth_profile(
        self,
        *,
        user_id: str,
        student_key: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Insert or update an authenticated Supabase Auth user profile cleanly."""
        existing = self.get_by_user_id(user_id) or self.get_by_student_key(student_key)
        trusted_role = payload.get("role") or (existing.get("role") if existing else "student")
        if trusted_role not in ("student", "investigator", "admin"):
            trusted_role = "student"

        full_payload = {
            **payload,
            "user_id": user_id,
            "student_key": student_key,
            "role": trusted_role,
        }
        rows = self._supabase_post(
            self._TABLE,
            full_payload,
            path_suffix="?on_conflict=student_key",
            prefer="resolution=merge-duplicates,return=representation",
        )
        if rows:
            return rows[0]
        return self.aux_store.upsert_profile(student_key, full_payload)

    def update_role(self, user_id_or_key: str, role: str) -> Optional[dict[str, Any]]:
        """Update role in Supabase `profiles` (or local fallback when table unavailable)."""
        if not self._is_table_missing(self._TABLE):
            try:
                r = self.client.patch(
                    "/rest/v1/profiles",
                    params={"user_id": f"eq.{user_id_or_key}"},
                    json={"role": role},
                    extra_headers={
                        "Prefer": "return=representation",
                        "Content-Type": "application/json",
                    },
                    timeout=8,
                )
                if r.ok and r.json():
                    return r.json()[0]
                self._mark_table_if_missing(self._TABLE, r)
            except requests.RequestException as exc:
                logger.warning("Supabase role patch failed, updating local profile: %s", exc)

        prof = (
            self.aux_store.get_profile_by_user_id(user_id_or_key)
            or self.aux_store.get_profile_by_key(user_id_or_key)
        )
        if prof:
            return self.aux_store.upsert_profile(prof["student_key"], {"role": role})
        return None

    def get_by_student_key(self, student_key: str) -> Optional[dict[str, Any]]:
        """Fetch a single profile by student_key."""
        rows = self._supabase_get(
            self._TABLE, {"student_key": f"eq.{student_key}", "select": "*", "limit": "1"}
        )
        if rows:
            return rows[0]
        return self.aux_store.get_profile_by_key(student_key)

    def get_by_user_id(self, user_id: str) -> Optional[dict[str, Any]]:
        """Fetch a single profile by Supabase Auth user_id."""
        rows = self._supabase_get(
            self._TABLE, {"user_id": f"eq.{user_id}", "select": "*", "limit": "1"}
        )
        if rows:
            return rows[0]
        return self.aux_store.get_profile_by_user_id(user_id)

    def list_profiles(self) -> list[dict[str, Any]]:
        """Return all stored profiles ordered newest first."""
        rows = self._supabase_get(
            self._TABLE, {"select": "*", "order": "created_at.desc", "limit": "200"}
        )
        if rows is not None:
            return rows
        return self.aux_store.list_profiles()
