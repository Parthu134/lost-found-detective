import logging
import time
from typing import Any, Optional

import requests

logger = logging.getLogger(__name__)


class SupabaseFallbackMixin:
    """Shared helper caching missing Supabase table lookups (404 PGRST205) cleanly."""

    _missing_until: dict[str, float] = {}
    _MISSING_TTL_SECONDS = 60.0

    def _is_table_missing(self, table: str) -> bool:
        return time.time() < self._missing_until.get(table, 0.0)

    def _mark_table_if_missing(self, table: str, resp: requests.Response) -> None:
        if resp.status_code == 404 and "PGRST205" in resp.text:
            self._missing_until[table] = time.time() + self._MISSING_TTL_SECONDS

    def _supabase_get(
        self, table: str, params: dict[str, Any], *, timeout: int = 8
    ) -> Optional[list[dict[str, Any]]]:
        if self._is_table_missing(table):
            return None
        try:
            r = self.client.get(f"/rest/v1/{table}", params=params, timeout=timeout)
            if r.ok:
                return r.json()
            self._mark_table_if_missing(table, r)
        except requests.RequestException as exc:
            logger.warning("Supabase GET /%s failed, falling back to local store: %s", table, exc)
        return None

    def _supabase_post(
        self,
        table: str,
        payload: dict[str, Any],
        *,
        path_suffix: str = "",
        prefer: str = "return=representation",
        timeout: int = 8,
    ) -> Optional[list[dict[str, Any]]]:
        if self._is_table_missing(table):
            return None
        try:
            r = self.client.post(
                f"/rest/v1/{table}{path_suffix}",
                json=payload,
                extra_headers={"Prefer": prefer, "Content-Type": "application/json"},
                timeout=timeout,
            )
            if r.ok:
                return r.json()
            self._mark_table_if_missing(table, r)
        except requests.RequestException as exc:
            logger.warning("Supabase POST /%s failed, falling back to local store: %s", table, exc)
        return None

    def _supabase_delete(self, table: str, params: dict[str, Any], *, timeout: int = 8) -> None:
        if self._is_table_missing(table):
            return
        try:
            r = self.client.delete(f"/rest/v1/{table}", params=params, timeout=timeout)
            if not r.ok:
                self._mark_table_if_missing(table, r)
        except requests.RequestException as exc:
            logger.warning("Supabase DELETE /%s failed, continuing local cleanup: %s", table, exc)
