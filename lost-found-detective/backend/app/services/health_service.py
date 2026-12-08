from typing import Any

from app.core.config import Settings
from app.repositories.item_repository import ItemRepository


class HealthService:
    """Provides service status and Supabase connectivity diagnostics."""

    def __init__(self, settings: Settings, item_repo: ItemRepository) -> None:
        self.settings = settings
        self.item_repo = item_repo

    def check_health(self, *, role: str = "student") -> dict[str, Any]:
        configured = self.settings.is_supabase_configured
        key_mode = self.settings.key_mode
        connected = False
        db_error = None
        if configured:
            connected, db_error = self.item_repo.ping()

        warning = None
        if key_mode == "sb_publishable":
            warning = (
                "SUPABASE_SERVICE_ROLE_KEY appears to be a publishable key; "
                "use an sb_secret_ or service_role key on the backend."
            )

        payload: dict[str, Any] = {
            "status": "ok",
            "supabase_configured": configured,
            "supabase_connected": connected,
            "key_mode": key_mode,
            "warning": warning,
            "db_error": db_error,
        }
        if role == "investigator":
            payload["agents"] = [
                "Vision Agent",
                "Description Agent",
                "Context Agent",
                "Matching Agent",
                "Verification Agent",
                "Recovery Agent",
            ]
        return payload
