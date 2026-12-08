import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any, Optional

import requests

from .config import Settings
from .exceptions import ConfigurationError, ForbiddenError, UnauthorizedError


def hash_password_pbkdf2(password: str, *, iterations: int = 600_000) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("ascii"), iterations)
    return f"pbkdf2_sha256${iterations}${salt}${dk.hex()}"


def verify_password_pbkdf2(password: str, stored_hash: str) -> bool:
    try:
        scheme, iter_s, salt, expected_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_s)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("ascii"), iterations)
        return hmac.compare_digest(dk.hex(), expected_hex)
    except (ValueError, TypeError):
        return False


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def _sign(payload_b64: str, secret: str) -> str:
    digest = hmac.new(
        secret.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return _b64url_encode(digest)


def issue_hmac_token(claims: dict, settings: Settings) -> dict:
    now = int(time.time())
    payload = {
        **claims,
        "iat": now,
        "exp": now + settings.token_ttl_seconds,
    }
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = _sign(payload_b64, settings.auth_token_secret)
    return {
        "access_token": f"{payload_b64}.{signature}",
        "token_type": "bearer",
        "role": claims["role"],
        "expires_in": settings.token_ttl_seconds,
    }


def decode_hmac_token(token: str, settings: Settings) -> dict:
    if not token or token.count(".") != 1:
        raise UnauthorizedError("Invalid or malformed access token.")
    payload_b64, provided_sig = token.split(".", 1)
    expected_sig = _sign(payload_b64, settings.auth_token_secret)
    if not hmac.compare_digest(provided_sig, expected_sig):
        raise UnauthorizedError("Invalid access token signature.")
    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception as exc:
        raise UnauthorizedError("Could not decode access token.") from exc

    if int(payload.get("exp", 0)) < int(time.time()):
        raise UnauthorizedError("Session has expired. Please sign in again.")
    return payload


def verify_supabase_access_token(token: str, settings: Settings) -> dict[str, Any]:
    """Validate a Supabase Auth JWT directly against Supabase Auth /auth/v1/user."""
    if not settings.is_supabase_configured:
        raise ConfigurationError("Supabase environment variables are missing.")
    try:
        r = requests.get(
            f"{settings.supabase_url}/auth/v1/user",
            headers={
                "apikey": settings.supabase_key,
                "Authorization": f"Bearer {token}",
            },
            timeout=10,
        )
    except requests.RequestException as exc:
        raise UnauthorizedError(f"Could not validate session with Supabase Auth: {exc}") from exc

    if not r.ok:
        raise UnauthorizedError("Invalid or expired Supabase session.")

    user = r.json()
    app_meta = user.get("app_metadata") or {}
    user_meta = user.get("user_metadata") or {}
    trusted_app_role = app_meta.get("role")
    role = trusted_app_role if trusted_app_role in ("investigator", "admin") else "student"

    email = (user.get("email") or "").strip().lower()
    phone = (user.get("phone") or user_meta.get("phone_whatsapp") or "").strip()
    student_key = email or (f"wa:{phone}" if phone else f"uid:{user.get('id')}")

    email_confirmed = bool(user.get("email_confirmed_at") or user.get("confirmed_at"))
    phone_confirmed = bool(user.get("phone_confirmed_at"))
    # For email-registered users, require actual email verification
    is_verified = (email_confirmed or phone_confirmed) if email else phone_confirmed

    return {
        "authenticated": True,
        "auth_provider": "supabase",
        "user_id": user.get("id"),
        "email": email or None,
        "phone_whatsapp": phone or None,
        "full_name": user_meta.get("full_name") or email or "Campus User",
        "institution": user_meta.get("institution") or None,
        "student_key": student_key,
        "role": role,
        "app_role": trusted_app_role,
        "email_verified": email_confirmed,
        "account_verified": is_verified or role in ("investigator", "admin"),
        "must_change_password": bool(app_meta.get("must_change_password")),
        "sub": user.get("id") or student_key,
    }


def issue_investigator_token(passcode: str, settings: Settings) -> dict:
    inv_code = settings.investigator_access_code
    adm_code = settings.admin_access_code
    if not inv_code and not adm_code:
        raise ConfigurationError("Investigator access is not configured on the server.")
    cleaned = (passcode or "").strip()
    if adm_code and hmac.compare_digest(cleaned, adm_code):
        return issue_hmac_token({"role": "admin", "sub": "campus-admin", "account_verified": True}, settings)
    if inv_code and hmac.compare_digest(cleaned, inv_code):
        return issue_hmac_token({"role": "investigator", "sub": "campus-investigator", "account_verified": True}, settings)
    raise UnauthorizedError("Invalid investigator access code.")


def issue_student_token(
    *,
    student_key: str,
    full_name: str,
    profile_id: Optional[str],
    user_id: Optional[str] = None,
    settings: Settings,
) -> dict:
    token_data = issue_hmac_token(
        {
            "role": "student",
            "sub": user_id or student_key,
            "user_id": user_id,
            "student_key": student_key,
            "full_name": full_name,
            "profile_id": profile_id,
            "account_verified": True,
        },
        settings,
    )
    token_data["student_key"] = student_key
    token_data["full_name"] = full_name
    return token_data


def extract_bearer_token(authorization_header: Optional[str]) -> Optional[str]:
    if not authorization_header:
        return None
    parts = authorization_header.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


def resolve_actor_from_header(
    authorization_header: Optional[str],
    settings: Settings,
    *,
    cookie_token: Optional[str] = None,
    strict: bool = False,
) -> dict[str, Any]:
    token = extract_bearer_token(authorization_header) or (cookie_token.strip() if cookie_token else None)
    if not token:
        if strict:
            raise UnauthorizedError("Authentication is required.")
        return {
            "authenticated": False,
            "role": "student",
            "user_id": None,
            "student_key": None,
            "email_verified": False,
            "account_verified": False,
            "sub": "anonymous-student",
        }

    try:
        if token.count(".") == 2:
            if not settings.is_supabase_configured:
                raise UnauthorizedError("Invalid or unrecognized access token.")
            return verify_supabase_access_token(token, settings)
        payload = decode_hmac_token(token, settings)
        return {
            "authenticated": True,
            "auth_provider": "hmac",
            "role": payload.get("role", "student"),
            "user_id": payload.get("user_id"),
            "student_key": payload.get("student_key"),
            "full_name": payload.get("full_name"),
            "email": payload.get("email"),
            "profile_id": payload.get("profile_id"),
            "email_verified": bool(payload.get("account_verified", True)),
            "account_verified": bool(payload.get("account_verified", True)),
            "must_change_password": bool(payload.get("must_change_password", False)),
            "sub": payload.get("sub", "user"),
        }
    except UnauthorizedError:
        if strict:
            raise
        return {
            "authenticated": False,
            "role": "student",
            "user_id": None,
            "student_key": None,
            "email_verified": False,
            "account_verified": False,
            "sub": "anonymous-student",
        }


def verify_investigator_actor(actor: dict[str, Any]) -> dict[str, Any]:
    if not actor.get("authenticated"):
        raise UnauthorizedError("Authentication is required.")
    if actor.get("role") not in ("investigator", "admin"):
        raise ForbiddenError("Investigator or administrator role is required.")
    return actor


def verify_admin_actor(actor: dict[str, Any]) -> dict[str, Any]:
    if not actor.get("authenticated"):
        raise UnauthorizedError("Authentication is required.")
    if actor.get("role") != "admin":
        raise ForbiddenError("Administrator role is required.")
    return actor


def verify_student_actor(actor: dict[str, Any]) -> dict[str, Any]:
    if not actor.get("authenticated"):
        raise UnauthorizedError("Authentication is required.")
    if actor.get("role") != "student":
        raise ForbiddenError("This endpoint is restricted to student accounts.")
    if not actor.get("account_verified", False):
        raise ForbiddenError("Please verify your email address before accessing the student workspace.")
    return actor
