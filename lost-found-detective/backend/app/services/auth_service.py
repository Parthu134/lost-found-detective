from typing import Any, Optional

import requests

from app.core.auth import (
    issue_hmac_token,
    verify_password_pbkdf2,
    verify_supabase_access_token,
)
from app.core.config import Settings
from app.core.exceptions import (
    AppError,
    ForbiddenError,
    UnauthorizedError,
    ValidationError,
)
from app.core.supabase import SupabaseClient
from app.repositories.profile_repository import ProfileRepository
from app.repositories.workflow_repository import WorkflowRepository


class AuthService:
    """Manages authenticated user profile sync, trusted role resolution, and admin user management."""

    def __init__(
        self,
        settings: Settings,
        client: SupabaseClient,
        profile_repo: ProfileRepository,
        workflow_repo: WorkflowRepository,
    ) -> None:
        self.settings = settings
        self.client = client
        self.profile_repo = profile_repo
        self.workflow_repo = workflow_repo

    def sync_actor_profile(self, actor: dict[str, Any]) -> dict[str, Any]:
        user_id = actor.get("user_id")
        student_key = actor.get("student_key") or (f"uid:{user_id}" if user_id else None)
        existing = (
            (self.profile_repo.get_by_user_id(str(user_id)) if user_id else None)
            or (self.profile_repo.get_by_student_key(student_key) if student_key else None)
        )

        # Trusted role comes ONLY from Supabase app_metadata or server-side profile, never user_metadata
        app_role = actor.get("app_role")
        if app_role in ("investigator", "admin"):
            effective_role = app_role
        elif actor.get("role") in ("investigator", "admin"):
            effective_role = actor["role"]
        elif existing and existing.get("role") in ("investigator", "admin"):
            effective_role = existing["role"]
        else:
            effective_role = "student"

        if user_id and student_key:
            prof = self.profile_repo.upsert_auth_profile(
                user_id=str(user_id),
                student_key=student_key,
                payload={
                    "full_name": existing.get("full_name") if existing and existing.get("full_name") else (actor.get("full_name") or "Campus User"),
                    "email": actor.get("email") or (existing.get("email") if existing else None),
                    "phone_whatsapp": (existing.get("phone_whatsapp") if existing else None) or actor.get("phone_whatsapp"),
                    "institution": (existing.get("institution") if existing else None) or actor.get("institution"),
                    "preferred_channel": (existing.get("preferred_channel") if existing else None) or "email",
                    "contact_consent": True if not existing else existing.get("contact_consent", True),
                    "role": effective_role,
                },
            )
            return {
                "authenticated": True,
                "user_id": str(user_id),
                "student_key": prof.get("student_key", student_key),
                "full_name": prof.get("full_name", actor.get("full_name")),
                "email": prof.get("email"),
                "phone_whatsapp": prof.get("phone_whatsapp"),
                "institution": prof.get("institution"),
                "preferred_channel": prof.get("preferred_channel", "email"),
                "contact_consent": prof.get("contact_consent", True),
                "email_verified": actor.get("email_verified", False),
                "account_verified": actor.get("account_verified", False),
                "must_change_password": actor.get("must_change_password", False),
                "role": effective_role,
            }

        return {
            "authenticated": bool(actor.get("authenticated")),
            "user_id": user_id,
            "student_key": student_key,
            "full_name": actor.get("full_name") or "Staff User",
            "email": actor.get("email"),
            "phone_whatsapp": actor.get("phone_whatsapp"),
            "institution": actor.get("institution"),
            "preferred_channel": "email",
            "contact_consent": True,
            "email_verified": actor.get("email_verified", True),
            "account_verified": actor.get("account_verified", True),
            "must_change_password": actor.get("must_change_password", False),
            "role": effective_role,
        }

    def authenticate_admin_login(self, *, username: str, password: str) -> dict[str, Any]:
        clean_user = (username or "").strip()
        if not clean_user or not password:
            raise ValidationError("Admin username and password are required.")

        # 1. Local development admin login via PBKDF2-SHA256 hash stored only in backend env
        if (
            self.settings.dev_admin_enabled
            and self.settings.dev_admin_username
            and self.settings.dev_admin_password_hash
            and clean_user.lower() == self.settings.dev_admin_username.lower()
        ):
            if not verify_password_pbkdf2(password, self.settings.dev_admin_password_hash):
                raise UnauthorizedError("Invalid administrator credentials.")

            tok = issue_hmac_token(
                {
                    "role": "admin",
                    "sub": f"dev-admin:{clean_user}",
                    "full_name": "Campus Administrator",
                    "email": self.settings.dev_admin_email,
                    "account_verified": True,
                    "must_change_password": True,
                },
                self.settings,
            )
            self.workflow_repo.log_audit(
                actor_role="admin",
                actor_id=clean_user,
                action="admin_login",
                target_type="auth",
                target_id=clean_user,
                summary=f"Development admin login succeeded for '{clean_user}'.",
            )
            return {
                **tok,
                "authenticated": True,
                "full_name": "Campus Administrator",
                "email": self.settings.dev_admin_email,
                "auth_provider": "admin_session",
                "must_change_password": True,
            }

        # 2. Production / Supabase Auth email-based staff login (rejects student accounts!)
        if "@" in clean_user and self.settings.is_supabase_configured:
            auth_key = self.settings.supabase_anon_key or self.settings.supabase_key
            try:
                r = requests.post(
                    f"{self.settings.supabase_url}/auth/v1/token?grant_type=password",
                    headers={"apikey": auth_key, "Content-Type": "application/json"},
                    json={"email": clean_user.lower(), "password": password},
                    timeout=12,
                )
            except requests.RequestException as exc:
                raise AppError(f"Could not reach Supabase Auth: {exc}", status_code=502) from exc

            if not r.ok:
                raise UnauthorizedError("Invalid administrator username or password.")

            tok_data = r.json()
            access_token = tok_data.get("access_token", "")
            actor = verify_supabase_access_token(access_token, self.settings)
            if actor.get("role") not in ("investigator", "admin"):
                raise ForbiddenError("Student accounts cannot sign in via Administrator Login.")

            self.workflow_repo.log_audit(
                actor_role=actor["role"],
                actor_id=clean_user.lower(),
                action="admin_login",
                target_type="auth",
                target_id=str(actor.get("user_id") or clean_user),
                summary=f"Staff login succeeded for {clean_user.lower()}.",
            )
            return {
                "access_token": access_token,
                "refresh_token": tok_data.get("refresh_token"),
                "token_type": "bearer",
                "auth_provider": "supabase",
                "role": actor["role"],
                "must_change_password": bool(actor.get("must_change_password")),
            }

        raise UnauthorizedError("Invalid administrator credentials.")

    def update_own_profile(
        self,
        actor: dict[str, Any],
        *,
        full_name: str,
        phone_whatsapp: Optional[str],
        institution: Optional[str],
        preferred_channel: str,
        contact_consent: bool,
    ) -> dict[str, Any]:
        pref = preferred_channel.strip().lower()
        if pref not in ("email", "whatsapp", "both"):
            pref = "email"

        synced = self.sync_actor_profile(actor)
        student_key = synced["student_key"]
        user_id = synced.get("user_id")

        payload = {
            "full_name": full_name.strip(),
            "email": synced.get("email"),
            "phone_whatsapp": (phone_whatsapp or "").strip() or None,
            "institution": (institution or "").strip() or None,
            "preferred_channel": pref,
            "contact_consent": contact_consent,
            "role": synced["role"],  # Keep server-side role immutable from user profile edits
        }
        if user_id:
            prof = self.profile_repo.upsert_auth_profile(
                user_id=str(user_id), student_key=student_key, payload=payload
            )
        else:
            prof = self.profile_repo.upsert_student_profile(student_key, payload)
        return {**synced, **prof, "role": synced["role"]}

    def list_users_for_admin(self) -> list[dict[str, Any]]:
        profiles = self.profile_repo.list_profiles()
        by_uid = {str(p.get("user_id")): p for p in profiles if p.get("user_id")}
        by_key = {str(p.get("student_key")): p for p in profiles if p.get("student_key")}

        merged: list[dict[str, Any]] = []
        seen_uids: set[str] = set()

        if self.settings.is_supabase_configured:
            try:
                r = self.client.get("/auth/v1/admin/users", timeout=15)
                if r.ok:
                    users = r.json().get("users") or []
                    for u in users:
                        uid = str(u.get("id"))
                        seen_uids.add(uid)
                        prof = by_uid.get(uid) or by_key.get((u.get("email") or "").lower()) or {}
                        app_role = (u.get("app_metadata") or {}).get("role")
                        role = app_role if app_role in ("student", "investigator", "admin") else prof.get("role", "student")
                        user_meta = u.get("user_metadata") or {}
                        merged.append(
                            {
                                "user_id": uid,
                                "email": u.get("email"),
                                "full_name": prof.get("full_name") or user_meta.get("full_name") or u.get("email") or "User",
                                "phone_whatsapp": prof.get("phone_whatsapp") or user_meta.get("phone_whatsapp"),
                                "institution": prof.get("institution") or user_meta.get("institution"),
                                "role": role,
                                "email_confirmed": bool(u.get("email_confirmed_at")),
                                "created_at": u.get("created_at"),
                            }
                        )
            except requests.RequestException:
                pass

        for p in profiles:
            uid = str(p.get("user_id") or "")
            if uid and uid in seen_uids:
                continue
            merged.append(
                {
                    "user_id": uid or p.get("student_key"),
                    "email": p.get("email"),
                    "full_name": p.get("full_name"),
                    "phone_whatsapp": p.get("phone_whatsapp"),
                    "institution": p.get("institution"),
                    "role": p.get("role", "student"),
                    "email_confirmed": True,
                    "created_at": p.get("created_at"),
                }
            )
        return merged

    def set_user_role(
        self,
        target_user_id: str,
        new_role: str,
        *,
        actor_id: str,
    ) -> dict[str, Any]:
        if new_role not in ("student", "investigator", "admin"):
            raise ValidationError("Role must be 'student', 'investigator', or 'admin'.")

        if self.settings.is_supabase_configured and "-" in target_user_id:
            try:
                r = requests.put(
                    f"{self.settings.supabase_url}/auth/v1/admin/users/{target_user_id}",
                    headers=self.client.build_headers({"Content-Type": "application/json"}),
                    json={"app_metadata": {"role": new_role}},
                    timeout=15,
                )
                if not r.ok and r.status_code != 404:
                    raise AppError(f"Failed to update Supabase Auth role: {r.text}", status_code=r.status_code)
            except requests.RequestException as exc:
                raise AppError(f"Could not reach Supabase Auth Admin API: {exc}", status_code=502) from exc

        updated = self.profile_repo.update_role(target_user_id, new_role)
        self.workflow_repo.log_audit(
            actor_role="admin",
            actor_id=actor_id,
            action="assign_role",
            target_type="user",
            target_id=target_user_id,
            summary=f"Updated user {target_user_id} role to '{new_role}'.",
        )
        return {"user_id": target_user_id, "role": new_role, "profile": updated}
