"""Local development initializer for the initial Findly admin account.

Usage:
  python scripts/init_dev_admin.py --username parthu --password 12345
"""
import argparse
from pathlib import Path
import sys

from dotenv import dotenv_values
import requests

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.auth import hash_password_pbkdf2
from app.core.config import get_settings
from app.core.supabase import SupabaseClient


def _upsert_env_lines(env_path: Path, updates: dict[str, str]) -> None:
    lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    seen: set[str] = set()
    new_lines: list[str] = []
    for line in lines:
        if "=" in line and not line.lstrip().startswith("#"):
            key = line.split("=", 1)[0].strip()
            if key in updates:
                new_lines.append(f"{key}={updates[key]}")
                seen.add(key)
                continue
        new_lines.append(line)
    for k, v in updates.items():
        if k not in seen:
            new_lines.append(f"{k}={v}")
    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize local dev admin account.")
    parser.add_argument("--username", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--email", default="parthu@admin.findly.local")
    args = parser.parse_args()

    settings = get_settings()
    if settings.environment == "production":
        raise SystemExit("Refusing to initialize dev admin in production environment.")

    pw_hash = hash_password_pbkdf2(args.password)
    env_path = BACKEND_DIR / ".env"
    fe_env = dotenv_values(BACKEND_DIR.parent / "frontend" / ".env")
    anon_key = fe_env.get("VITE_SUPABASE_ANON_KEY", "")

    updates = {
        "ENVIRONMENT": "development",
        "DEV_ADMIN_ENABLED": "true",
        "DEV_ADMIN_USERNAME": args.username.strip(),
        "DEV_ADMIN_PASSWORD_HASH": pw_hash,
        "DEV_ADMIN_EMAIL": args.email.strip().lower(),
    }
    if anon_key:
        updates["SUPABASE_ANON_KEY"] = anon_key
    _upsert_env_lines(env_path, updates)

    # Sync confirmed Admin user in Supabase Auth so admin login issues real Supabase JWTs
    if settings.is_supabase_configured:
        client = SupabaseClient(settings)
        headers = client.build_headers({"Content-Type": "application/json"})
        list_r = requests.get(f"{settings.supabase_url}/auth/v1/admin/users", headers=headers, timeout=15)
        existing_id = None
        if list_r.ok:
            for u in list_r.json().get("users") or []:
                if (u.get("email") or "").lower() == args.email.strip().lower():
                    existing_id = u.get("id")
                    break
        if existing_id:
            r = requests.put(
                f"{settings.supabase_url}/auth/v1/admin/users/{existing_id}",
                headers=headers,
                json={
                    "password": args.password,
                    "email_confirm": True,
                    "user_metadata": {"full_name": "Campus Administrator"},
                    "app_metadata": {"role": "admin", "must_change_password": True},
                },
                timeout=15,
            )
            print("Updated Supabase Auth dev admin:", r.status_code)
        else:
            r = requests.post(
                f"{settings.supabase_url}/auth/v1/admin/users",
                headers=headers,
                json={
                    "email": args.email.strip().lower(),
                    "password": args.password,
                    "email_confirm": True,
                    "user_metadata": {"full_name": "Campus Administrator"},
                    "app_metadata": {"role": "admin", "must_change_password": True},
                },
                timeout=15,
            )
            print("Created Supabase Auth dev admin:", r.status_code)

    print(f"Configured local dev admin '{args.username}' with PBKDF2-SHA256 hash in backend/.env")


if __name__ == "__main__":
    main()
