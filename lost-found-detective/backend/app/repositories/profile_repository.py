import time
from typing import Any, Optional

import requests

from app.core.supabase import SupabaseClient

from .local_aux_store import LocalAuxStore


class ProfileRepository:
    """Data access layer for user profiles in Supabase `profiles` with SQLite fallback."""

    _missing_until: float = 0.0

    def __init__(
        self, client: SupabaseClient, aux_store: Optional[LocalAuxStore] = None
    ) -> None:
        self.client = client
        self.aux_store = aux_store or LocalAuxStore()

    def _table_missing(self) -> bool:
        return time.time() < ProfileRepository._missing_until

    def _mark_if_missing(self, r: requests.Response) -> None:
        if r.status_code == 404 and "PGRST205" in r.text:
            ProfileRepository._missing_until = time.time() + 60.0

    def upsert_student_profile(
        self, student_key: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        # Never allow self-registration / upsert to assign elevated roles
        safe_payload = {k: v for k, v in payload.items() if k != "role"}
        existing = self.get_by_student_key(student_key)
        preserved_role = existing.get("role", "student") if existing else "student"
        full_payload = {**safe_payload, "student_key": student_key, "role": preserved_role}
        try:
            r = self.client.post(
                "/rest/v1/profiles?on_conflict=student_key",
                json=full_payload,
                extra_headers={
                    "Prefer": "resolution=merge-duplicates,return=representation",
                    "Content-Type": "application/json",
                },
                timeout=15,
            )
            if r.ok:
                rows = r.json()
                if rows:
                    return rows[0]
        except requests.RequestException:
            pass
        return self.aux_store.upsert_profile(student_key, full_payload)

    def upsert_auth_profile(
        self,
        *,
        user_id: str,
        student_key: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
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
        try:
            r = self.client.post(
                "/rest/v1/profiles?on_conflict=student_key",
                json=full_payload,
                extra_headers={
                    "Prefer": "resolution=merge-duplicates,return=representation",
                    "Content-Type": "application/json",
                },
                timeout=15,
            )
            if r.ok:
                rows = r.json()
                if rows:
                    return rows[0]
        except requests.RequestException:
            pass
        return self.aux_store.upsert_profile(student_key, full_payload)

    def update_role(self, user_id_or_key: str, role: str) -> Optional[dict[str, Any]]:
        try:
            r = self.client.patch(
                "/rest/v1/profiles",
                params={"user_id": f"eq.{user_id_or_key}"},
                json={"role": role},
                extra_headers={
                    "Prefer": "return=representation",
                    "Content-Type": "application/json",
                },
                timeout=15,
            )
            if r.ok and r.json():
                return r.json()[0]
        except requests.RequestException:
            pass
        prof = self.aux_store.get_profile_by_user_id(user_id_or_key) or self.aux_store.get_profile_by_key(user_id_or_key)
        if prof:
            return self.aux_store.upsert_profile(prof["student_key"], {"role": role})
        return None

    def get_by_student_key(self, student_key: str) -> Optional[dict[str, Any]]:
        try:
            r = self.client.get(
                "/rest/v1/profiles",
                params={"student_key": f"eq.{student_key}", "select": "*", "limit": "1"},
                timeout=15,
            )
            if r.ok:
                rows = r.json()
                if rows:
                    return rows[0]
        except requests.RequestException:
            pass
        return self.aux_store.get_profile_by_key(student_key)

    def get_by_user_id(self, user_id: str) -> Optional[dict[str, Any]]:
        try:
            r = self.client.get(
                "/rest/v1/profiles",
                params={"user_id": f"eq.{user_id}", "select": "*", "limit": "1"},
                timeout=15,
            )
            if r.ok:
                rows = r.json()
                if rows:
                    return rows[0]
        except requests.RequestException:
            pass
        return self.aux_store.get_profile_by_user_id(user_id)

    def list_profiles(self) -> list[dict[str, Any]]:
        if not self._table_missing():
            try:
                r = self.client.get(
                    "/rest/v1/profiles",
                    params={"select": "*", "order": "created_at.desc", "limit": "200"},
                    timeout=8,
                )
                if r.ok:
                    return r.json()
                self._mark_if_missing(r)
            except requests.RequestException:
                pass
        return self.aux_store.list_profiles()
