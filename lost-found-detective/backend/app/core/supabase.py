from typing import Any, Optional

import requests

from .config import Settings
from .exceptions import ConfigurationError


def is_jwt_key(key: str) -> bool:
    return key.startswith("eyJ") and key.count(".") == 2


class SupabaseClient:
    """Thin HTTP client wrapper for Supabase PostgREST and Storage APIs."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def base_url(self) -> str:
        return self.settings.supabase_url

    @property
    def bucket(self) -> str:
        return self.settings.supabase_bucket

    def build_headers(self, extra: Optional[dict[str, str]] = None) -> dict[str, str]:
        if not self.settings.is_supabase_configured:
            raise ConfigurationError("Supabase environment variables are missing.")
        key = self.settings.supabase_key
        headers = {"apikey": key}
        # Only legacy JWT service_role keys belong in Authorization: Bearer.
        # New sb_secret_ keys are opaque tokens and fail with "invalid JWT" if sent as Bearer.
        if is_jwt_key(key):
            headers["Authorization"] = f"Bearer {key}"
        if extra:
            headers.update(extra)
        return headers

    def get(self, path: str, params: Optional[dict[str, Any]] = None, timeout: int = 25) -> requests.Response:
        return requests.get(
            f"{self.base_url}{path}",
            params=params,
            headers=self.build_headers(),
            timeout=timeout,
        )

    def post(
        self,
        path: str,
        *,
        json: Any = None,
        data: Any = None,
        extra_headers: Optional[dict[str, str]] = None,
        timeout: int = 25,
    ) -> requests.Response:
        return requests.post(
            f"{self.base_url}{path}",
            json=json,
            data=data,
            headers=self.build_headers(extra_headers),
            timeout=timeout,
        )

    def patch(
        self,
        path: str,
        *,
        params: Optional[dict[str, Any]] = None,
        json: Any = None,
        extra_headers: Optional[dict[str, str]] = None,
        timeout: int = 25,
    ) -> requests.Response:
        return requests.patch(
            f"{self.base_url}{path}",
            params=params,
            json=json,
            headers=self.build_headers(extra_headers),
            timeout=timeout,
        )

    def delete(
        self,
        path: str,
        *,
        params: Optional[dict[str, Any]] = None,
        extra_headers: Optional[dict[str, str]] = None,
        timeout: int = 25,
    ) -> requests.Response:
        return requests.delete(
            f"{self.base_url}{path}",
            params=params,
            headers=self.build_headers(extra_headers),
            timeout=timeout,
        )
