from functools import lru_cache
import os
from pathlib import Path
import secrets

from dotenv import load_dotenv

_BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(_BACKEND_DIR / ".env")
if not os.getenv("SUPABASE_URL"):
    _FALLBACK_ENV = _BACKEND_DIR.parent / "supabase" / ".env"
    if _FALLBACK_ENV.exists():
        load_dotenv(_FALLBACK_ENV)

_EPHEMERAL_TOKEN_SECRET = secrets.token_hex(32)


class Settings:
    """Application configuration loaded from environment variables."""

    def __init__(self) -> None:
        self.app_name: str = "Lost & Found Detective API"
        self.app_version: str = "2.1.0"
        self.environment: str = os.getenv("ENVIRONMENT", "development").strip().lower()
        self.supabase_url: str = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
        self.supabase_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        self.supabase_anon_key: str = os.getenv("SUPABASE_ANON_KEY", "").strip()
        self.supabase_bucket: str = os.getenv("SUPABASE_BUCKET", "items").strip() or "items"
        self.frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "*").strip() or "*"
        self.enable_sentence_transformers: bool = (
            os.getenv("ENABLE_SENTENCE_TRANSFORMERS", "false").lower() in ("1", "true", "yes")
        )
        self.investigator_access_code: str = os.getenv("INVESTIGATOR_ACCESS_CODE", "").strip()
        self.admin_access_code: str = os.getenv("ADMIN_ACCESS_CODE", "").strip()
        self.auth_token_secret: str = (
            os.getenv("AUTH_TOKEN_SECRET", "").strip() or _EPHEMERAL_TOKEN_SECRET
        )
        self.token_ttl_seconds: int = 12 * 3600
        self.max_image_bytes: int = 5 * 1024 * 1024

        # Local development admin account (configured via backend/.env only; disabled in production)
        self.dev_admin_enabled: bool = (
            os.getenv("DEV_ADMIN_ENABLED", "false").lower() in ("1", "true", "yes")
            and self.environment != "production"
        )
        self.dev_admin_username: str = os.getenv("DEV_ADMIN_USERNAME", "").strip()
        self.dev_admin_password_hash: str = os.getenv("DEV_ADMIN_PASSWORD_HASH", "").strip()
        self.dev_admin_email: str = os.getenv("DEV_ADMIN_EMAIL", "parthu@admin.findly.local").strip().lower()

        # Email configuration (SMTP or Resend)
        self.smtp_host: str = os.getenv("SMTP_HOST", "").strip()
        self.smtp_port: int = int(os.getenv("SMTP_PORT", "587") or 587)
        self.smtp_user: str = os.getenv("SMTP_USER", "").strip()
        self.smtp_password: str = os.getenv("SMTP_PASSWORD", "").strip()
        self.smtp_from_email: str = os.getenv("SMTP_FROM_EMAIL", "").strip() or self.smtp_user
        self.smtp_use_tls: bool = os.getenv("SMTP_USE_TLS", "true").lower() in ("1", "true", "yes")
        self.resend_api_key: str = os.getenv("RESEND_API_KEY", "").strip()

        # WhatsApp configuration (Meta WhatsApp Business Cloud API or Twilio WhatsApp)
        self.whatsapp_access_token: str = os.getenv("WHATSAPP_ACCESS_TOKEN", "").strip()
        self.whatsapp_phone_number_id: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip()
        self.whatsapp_template_lost: str = os.getenv("WHATSAPP_TEMPLATE_LOST", "").strip()
        self.whatsapp_template_found: str = os.getenv("WHATSAPP_TEMPLATE_FOUND", "").strip()
        self.twilio_account_sid: str = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
        self.twilio_auth_token: str = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
        self.twilio_whatsapp_from: str = os.getenv("TWILIO_WHATSAPP_FROM", "").strip()

    @property
    def cors_origins(self) -> list[str]:
        defaults = ["http://localhost:5173", "http://127.0.0.1:5173"]
        if not self.frontend_origin or self.frontend_origin == "*":
            return defaults
        configured = [o.strip().rstrip("/") for o in self.frontend_origin.split(",") if o.strip() and o.strip() != "*"]
        return list(dict.fromkeys([*configured, *defaults]))

    @property
    def cookie_secure(self) -> bool:
        return self.environment == "production"

    @property
    def cookie_samesite(self) -> str:
        return "none" if self.cookie_secure else "lax"

    @property
    def is_supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_key)

    @property
    def email_configured(self) -> bool:
        return bool(self.resend_api_key and self.smtp_from_email) or bool(
            self.smtp_host and self.smtp_user and self.smtp_password
        )

    @property
    def whatsapp_configured(self) -> bool:
        return bool(self.whatsapp_access_token and self.whatsapp_phone_number_id) or bool(
            self.twilio_account_sid and self.twilio_auth_token and self.twilio_whatsapp_from
        )

    @property
    def key_mode(self) -> str:
        key = self.supabase_key
        if not key:
            return "missing"
        if key.startswith("sb_secret_"):
            return "sb_secret"
        if key.startswith("sb_publishable_"):
            return "sb_publishable"
        if key.startswith("eyJ") and key.count(".") == 2:
            return "legacy_jwt"
        return "custom"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
