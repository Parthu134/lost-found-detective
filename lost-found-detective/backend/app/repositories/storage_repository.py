import uuid

import requests

from app.core.exceptions import AppError, StorageError
from app.core.supabase import SupabaseClient
from app.utils.helpers import sanitize_filename


class StorageRepository:
    """Data access layer for Supabase Storage image persistence."""

    def __init__(self, client: SupabaseClient) -> None:
        self.client = client

    def _ensure_public_bucket(self) -> None:
        bucket = self.client.bucket
        try:
            self.client.post(
                "/storage/v1/bucket",
                json={"id": bucket, "name": bucket, "public": True},
                extra_headers={"Content-Type": "application/json"},
                timeout=20,
            )
        except requests.RequestException:
            pass

    def upload_image(self, file_bytes: bytes, filename: str, content_type: str) -> str:
        bucket = self.client.bucket
        clean_name = sanitize_filename(filename)
        safe_name = f"{uuid.uuid4().hex}_{clean_name}"
        path = f"/storage/v1/object/{bucket}/{safe_name}"
        headers = {
            "Content-Type": content_type or "application/octet-stream",
            "x-upsert": "true",
        }

        try:
            r = self.client.post(path, data=file_bytes, extra_headers=headers, timeout=60)
        except requests.RequestException as exc:
            raise StorageError(f"Could not reach Supabase Storage: {exc}") from exc

        if not r.ok and ("Bucket not found" in r.text or "NoSuchBucket" in r.text):
            self._ensure_public_bucket()
            try:
                r = self.client.post(path, data=file_bytes, extra_headers=headers, timeout=60)
            except requests.RequestException as exc:
                raise StorageError(f"Could not reach Supabase Storage: {exc}") from exc

        if not r.ok:
            if "row-level security" in r.text.lower() or r.status_code == 403:
                raise AppError(
                    f"Storage upload denied by RLS for bucket '{bucket}'. "
                    "Verify SUPABASE_SERVICE_ROLE_KEY uses your secret key (sb_secret_... or service_role JWT), "
                    "not a publishable key, and that the storage bucket exists.",
                    status_code=403,
                )
            raise AppError(
                f"Image upload failed: {r.text}. Check that the '{bucket}' bucket exists and is public.",
                status_code=r.status_code,
            )

        return f"{self.client.base_url}/storage/v1/object/public/{bucket}/{safe_name}"

    def delete_image_by_url(self, image_url: str) -> bool:
        bucket = self.client.bucket
        marker = f"/storage/v1/object/public/{bucket}/"
        if not image_url or marker not in image_url:
            return False
        object_name = image_url.split(marker, 1)[1].split("?", 1)[0].lstrip("/")
        if not object_name:
            return False
        try:
            r = self.client.delete(f"/storage/v1/object/{bucket}/{object_name}", timeout=20)
            if r.ok or r.status_code == 404 or "not found" in r.text.lower():
                return True
            return False
        except requests.RequestException:
            return False
