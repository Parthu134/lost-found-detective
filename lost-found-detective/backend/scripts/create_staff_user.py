"""CLI helper to create or promote an authorized Investigator or Admin in Supabase Auth."""
import argparse
import sys
from pathlib import Path

import requests

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.core.supabase import SupabaseClient


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or promote a Findly staff user.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--name", default="Campus Investigator")
    parser.add_argument("--role", choices=["investigator", "admin"], default="investigator")
    args = parser.parse_args()

    settings = get_settings()
    client = SupabaseClient(settings)
    headers = client.build_headers({"Content-Type": "application/json"})

    r = requests.post(
        f"{settings.supabase_url}/auth/v1/admin/users",
        headers=headers,
        json={
            "email": args.email,
            "password": args.password,
            "email_confirm": True,
            "user_metadata": {"full_name": args.name},
            "app_metadata": {"role": args.role},
        },
        timeout=15,
    )
    if r.ok:
        user = r.json()
        print(f"Created {args.role} user id={user.get('id')} email={user.get('email')}")
    else:
        print(f"Status {r.status_code}: {r.text}")
        sys.exit(1)


if __name__ == "__main__":
    main()
