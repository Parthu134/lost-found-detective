import asyncio
from io import BytesIO
import json
import sys
from pathlib import Path
from typing import Any, Optional
from unittest.mock import patch

import httpx
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.dependencies import (
    get_item_repository,
    get_profile_repository,
    get_storage_repository,
    get_workflow_repository,
)
from app.core.auth import (
    hash_password_pbkdf2,
    issue_hmac_token,
    verify_password_pbkdf2,
    verify_supabase_access_token,
)
from app.core.config import Settings, get_settings
from app.core.supabase import SupabaseClient
from app.main import create_app


def _make_image_bytes(color=(242, 242, 245)) -> bytes:
    img = Image.new("RGB", (120, 120), color=color)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class InMemoryItemRepository:
    def __init__(self) -> None:
        self.rows: list[dict[str, Any]] = []
        self._seq = 0
        self.fail_next_delete = False

    def ping(self):
        return True, None

    def list_items(
        self,
        *,
        item_type: Optional[str] = None,
        status: Optional[str] = None,
        category: Optional[str] = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        res = list(self.rows)
        if item_type in ("lost", "found"):
            res = [r for r in res if r["item_type"] == item_type]
        if status in ("open", "matched", "recovered"):
            res = [r for r in res if r["status"] == status]
        if category and category.lower() != "all":
            res = [r for r in res if r["category"] == category]
        return res[:limit]

    def get_by_id(self, item_id: str) -> Optional[dict[str, Any]]:
        return next((r for r in self.rows if r["id"] == item_id), None)

    def list_active_found_items(self, limit: int = 100) -> list[dict[str, Any]]:
        return [
            r
            for r in self.rows
            if r["item_type"] == "found" and r["status"] != "recovered"
        ][:limit]

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        row = dict(payload)
        self._seq += 1
        row["id"] = f"item-{self._seq}"
        row["created_at"] = "2026-12-08T11:00:00+00:00"
        self.rows.append(row)
        return dict(row)

    def update(self, item_id: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
        updated = []
        for r in self.rows:
            if r["id"] == item_id:
                r.update(payload)
                updated.append(dict(r))
        return updated

    def delete_items(self, item_ids: list[str]) -> list[str]:
        if self.fail_next_delete:
            self.fail_next_delete = False
            from app.core.exceptions import DatabaseError
            raise DatabaseError("Simulated DB cleanup failure")
        id_set = {str(x) for x in item_ids}
        self.rows = [r for r in self.rows if str(r.get("id")) not in id_set]
        return list(id_set)

    def is_image_referenced(self, image_url: str, *, exclude_ids: set[str] | None = None) -> bool:
        excl = exclude_ids or set()
        return any(r.get("image_url") == image_url and str(r.get("id")) not in excl for r in self.rows)


class InMemoryProfileRepository:
    def __init__(self) -> None:
        self.profiles: dict[str, dict[str, Any]] = {}

    def upsert_student_profile(self, student_key: str, payload: dict[str, Any]) -> dict[str, Any]:
        safe = {k: v for k, v in payload.items() if k != "role"}
        existing = self.profiles.get(student_key, {})
        rec = {
            **existing,
            **safe,
            "id": existing.get("id") or f"prof-{len(self.profiles)+1}",
            "student_key": student_key,
            "role": existing.get("role", "student"),
        }
        self.profiles[student_key] = rec
        return dict(rec)

    def upsert_auth_profile(self, *, user_id: str, student_key: str, payload: dict[str, Any]) -> dict[str, Any]:
        existing = self.profiles.get(student_key, {})
        rec = {
            **existing,
            **payload,
            "id": existing.get("id") or f"prof-{len(self.profiles)+1}",
            "user_id": user_id,
            "student_key": student_key,
        }
        self.profiles[student_key] = rec
        return dict(rec)

    def update_role(self, user_id_or_key: str, role: str) -> Optional[dict[str, Any]]:
        for k, p in self.profiles.items():
            if str(p.get("user_id")) == str(user_id_or_key) or k == user_id_or_key:
                p["role"] = role
                return dict(p)
        return None

    def get_by_student_key(self, student_key: str) -> Optional[dict[str, Any]]:
        return self.profiles.get(student_key)

    def get_by_user_id(self, user_id: str) -> Optional[dict[str, Any]]:
        return next((p for p in self.profiles.values() if str(p.get("user_id")) == str(user_id)), None)

    def list_profiles(self) -> list[dict[str, Any]]:
        return list(self.profiles.values())


class InMemoryWorkflowRepository:
    def __init__(self) -> None:
        self.reviews: dict[tuple[str, str], dict[str, Any]] = {}
        self.notifications: list[dict[str, Any]] = []
        self.audits: list[dict[str, Any]] = []
        self.recovery_records: list[dict[str, Any]] = []

    def upsert_match_review(self, lost_id: str, found_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        key = (lost_id, found_id)
        existing = self.reviews.get(key, {})
        rec = {
            "id": existing.get("id") or f"rev-{len(self.reviews)+1}",
            "lost_item_id": lost_id,
            "found_item_id": found_id,
            "updated_at": "2026-12-08T12:00:00+00:00",
            **existing,
            **payload,
        }
        self.reviews[key] = rec
        return dict(rec)

    def get_match_review(self, lost_id: str, found_id: str) -> Optional[dict[str, Any]]:
        return self.reviews.get((lost_id, found_id))

    def list_match_reviews(self) -> list[dict[str, Any]]:
        return list(self.reviews.values())

    def create_notification(self, payload: dict[str, Any]) -> dict[str, Any]:
        rec = {"id": f"notif-{len(self.notifications)+1}", "created_at": "2026-12-08T12:05:00+00:00", **payload}
        self.notifications.insert(0, rec)
        return dict(rec)

    def list_notifications(self, match_id: Optional[str] = None) -> list[dict[str, Any]]:
        if match_id:
            return [n for n in self.notifications if n["match_id"] == match_id]
        return list(self.notifications)

    def log_audit(self, **kwargs) -> dict[str, Any]:
        rec = {"id": f"audit-{len(self.audits)+1}", "created_at": "2026-12-08T12:06:00+00:00", **kwargs}
        self.audits.insert(0, rec)
        return dict(rec)

    def list_audits(self, limit: int = 30) -> list[dict[str, Any]]:
        return self.audits[:limit]

    def delete_reviews_for_items(self, item_ids: list[str]) -> None:
        id_set = {str(x) for x in item_ids}
        self.reviews = {
            k: v
            for k, v in self.reviews.items()
            if str(k[0]) not in id_set and str(k[1]) not in id_set
        }

    def delete_notifications_for_items(self, item_ids: list[str]) -> None:
        id_set = {str(x) for x in item_ids}
        self.notifications = [
            n
            for n in self.notifications
            if str(n.get("lost_item_id")) not in id_set
            and str(n.get("found_item_id")) not in id_set
        ]

    def create_recovery_record(self, payload: dict[str, Any]) -> dict[str, Any]:
        rec = {"id": f"rec-{len(self.recovery_records)+1}", **payload}
        self.recovery_records.insert(0, rec)
        return dict(rec)

    def list_recovery_records(self, limit: int = 50) -> list[dict[str, Any]]:
        return self.recovery_records[:limit]


class FakeStorageRepository:
    def __init__(self) -> None:
        self._seq = 0
        self.deleted_urls: list[str] = []

    def upload_image(self, file_bytes: bytes, filename: str, content_type: str) -> str:
        self._seq += 1
        return f"https://example.supabase.co/storage/v1/object/public/items/{self._seq}_{filename}"

    def delete_image_by_url(self, image_url: str) -> bool:
        self.deleted_urls.append(image_url)
        return True


def test_tampered_user_metadata_role_is_ignored():
    settings = Settings()
    settings.supabase_url = "https://example.supabase.co"
    settings.supabase_key = "sb_secret_test"

    class FakeResp:
        ok = True

        def json(self):
            return {
                "id": "uid-evil-student",
                "email": "attacker@campus.edu",
                "user_metadata": {"full_name": "Evil Student", "role": "admin"},
                "app_metadata": {},
            }

    with patch("app.core.auth.requests.get", return_value=FakeResp()):
        actor = verify_supabase_access_token("eyJheader.payload.sig", settings)
        assert actor["role"] == "student"
        assert actor["account_verified"] is False


def test_pbkdf2_password_hashing():
    hashed = hash_password_pbkdf2("12345", iterations=10_000)
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password_pbkdf2("12345", hashed) is True
    assert verify_password_pbkdf2("wrong", hashed) is False


def test_supabase_headers_key_modes():
    s1 = Settings()
    s1.supabase_url = "https://example.supabase.co"
    s1.supabase_key = "sb_secret_abc123"
    c1 = SupabaseClient(s1)
    assert c1.build_headers() == {"apikey": "sb_secret_abc123"}

    s2 = Settings()
    s2.supabase_url = "https://example.supabase.co"
    s2.supabase_key = "eyJhbGciOiJIUzI1NiJ9.payload.sig"
    c2 = SupabaseClient(s2)
    h2 = c2.build_headers()
    assert h2["Authorization"] == f"Bearer {s2.supabase_key}"


async def _run_full_workflow():
    app = create_app()
    fake_items = InMemoryItemRepository()
    fake_profiles = InMemoryProfileRepository()
    fake_workflow = InMemoryWorkflowRepository()
    fake_storage = FakeStorageRepository()

    test_settings = Settings()
    test_settings.environment = "development"
    test_settings.dev_admin_enabled = True
    test_settings.dev_admin_username = "parthu"
    test_settings.dev_admin_password_hash = hash_password_pbkdf2("12345", iterations=10_000)
    test_settings.investigator_access_code = "inv-pass-2026"
    test_settings.admin_access_code = "adm-pass-2026"
    test_settings.auth_token_secret = "unit-test-hmac-secret"
    test_settings.supabase_url = ""
    test_settings.supabase_key = ""

    app.dependency_overrides[get_settings] = lambda: test_settings
    app.dependency_overrides[get_item_repository] = lambda: fake_items
    app.dependency_overrides[get_profile_repository] = lambda: fake_profiles
    app.dependency_overrides[get_workflow_repository] = lambda: fake_workflow
    app.dependency_overrides[get_storage_repository] = lambda: fake_storage

    img_bytes = _make_image_bytes((240, 240, 244))

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        # 1. Student A & Student B sessions
        r_sa = await client.post(
            "/auth/student/session",
            json={
                "full_name": "Student A",
                "email": "alice@campus.edu",
                "phone_whatsapp": "+919876543210",
                "preferred_channel": "email",
                "contact_consent": True,
            },
        )
        hdr_a = {"Authorization": f"Bearer {r_sa.json()['access_token']}"}

        r_sb = await client.post(
            "/auth/student/session",
            json={
                "full_name": "Student B",
                "email": "bob@campus.edu",
                "phone_whatsapp": "+919811112222",
                "preferred_channel": "both",
                "contact_consent": True,
            },
        )
        hdr_b = {"Authorization": f"Bearer {r_sb.json()['access_token']}"}

        # Scenario A: New student with 0 lost reports & 0 approved matches
        assert (await client.get("/items/my?item_type=lost", headers=hdr_a)).json() == []
        assert (await client.get("/student/matches", headers=hdr_a)).json() == []

        # 2. Student A reports lost charger; Student B reports found charger
        r_lost = await client.post(
            "/items",
            headers=hdr_a,
            data={
                "item_type": "lost",
                "title": "White Oppo Charger",
                "category": "Electronics",
                "description": "White Oppo fast charger lost in Library",
                "location": "Library",
                "reported_at": "2026-12-08T09:00:00Z",
                "reporter_name": "Student A",
                "reporter_email": "alice@campus.edu",
                "reporter_phone": "+919876543210",
            },
            files={"image": ("charger.png", img_bytes, "image/png")},
        )
        assert r_lost.status_code == 200
        lost_id = r_lost.json()["id"]

        r_found = await client.post(
            "/items",
            headers=hdr_b,
            data={
                "item_type": "found",
                "title": "White Oppo Charger",
                "category": "Electronics",
                "description": "White Oppo charger with black cable found in Central Library",
                "location": "Central Library",
                "reported_at": "2026-12-08T10:00:00Z",
                "private_clue": "Blue tape near the plug",
                "reporter_name": "Student B",
                "reporter_email": "bob@campus.edu",
                "reporter_phone": "+919811112222",
                "preferred_channel": "both",
                "contact_consent": "true",
            },
            files={"image": ("found.png", img_bytes, "image/png")},
        )
        assert r_found.status_code == 200
        found_id = r_found.json()["id"]

        # 3. Scenario B: Student A has an active lost report but 0 approved matches; Student B sees only B's own items (never A's lost report)
        assert len((await client.get("/items/my?item_type=lost", headers=hdr_a)).json()) == 1
        assert (await client.get("/items/my?item_type=lost", headers=hdr_b)).json() == []
        assert (await client.get("/student/matches", headers=hdr_a)).json() == []
        assert (await client.get(f"/items/{found_id}", headers=hdr_a)).status_code == 403
        assert (await client.get("/investigator/overview", headers=hdr_a)).status_code == 403
        assert (await client.get("/admin/users", headers=hdr_a)).status_code == 403

        # 4. Investigator logs in, checks 6-agent monitor, reviews & approves match, cannot access Admin endpoints
        tok_inv = (await client.post("/auth/investigator/login", json={"passcode": "inv-pass-2026"})).json()["access_token"]
        hdr_inv = {"Authorization": f"Bearer {tok_inv}"}
        assert (await client.get("/admin/users", headers=hdr_inv)).status_code == 403

        r_agents = await client.get("/investigator/agents", headers=hdr_inv)
        assert r_agents.status_code == 200
        assert len(r_agents.json()["agents"]) == 6

        r_app = await client.post(
            "/investigator/reviews",
            headers=hdr_inv,
            json={"lost_item_id": lost_id, "found_item_id": found_id, "decision": "approved"},
        )
        assert r_app.status_code == 200

        # 5. Investigator sends email notifications to both parties
        with patch("app.services.communication_service.CommunicationService._dispatch_email", return_value=("sent", "msg-999", None)):
            r_send = await client.post(
                "/investigator/notifications/send",
                headers=hdr_inv,
                json={"lost_item_id": lost_id, "found_item_id": found_id, "channel": "email", "target": "both", "confirm": True},
            )
            assert r_send.status_code == 200
            assert all(x["delivery_status"] == "sent" for x in r_send.json()["results"])

        # 6. Student A now sees approved potential match + permitted finder contact info (no scores/agents/private clues!)
        r_sm = await client.get("/student/matches", headers=hdr_a)
        assert r_sm.status_code == 200
        matches = r_sm.json()
        assert len(matches) == 1
        assert matches[0]["finder_contact"]["contact_shared"] is True
        assert matches[0]["finder_contact"]["finder_email"] == "bob@campus.edu"
        assert matches[0]["finder_contact"]["finder_phone"] == "+919811112222"
        sm_raw = json.dumps(matches)
        for forbidden in ("private_clue", "agent_trace", "Hamming", "\"score\"", "\"weight\""):
            assert forbidden not in sm_raw

        # 7. Student A completes ownership verification
        r_ver = await client.post(
            "/verify",
            headers=hdr_a,
            json={"lost_item_id": lost_id, "found_item_id": found_id, "answer": "Blue tape near the plug"},
        )
        assert r_ver.status_code == 200 and r_ver.json()["verified"] is True

        # 8. Investigator coordinates handover & recovery -> atomic cleanup & minimal recovery record
        r_hand = await client.post(
            f"/investigator/handover/{found_id}",
            headers=hdr_inv,
            json={"lost_item_id": lost_id, "handover_notes": "ID verified"},
        )
        assert r_hand.status_code == 200
        hand_json = r_hand.json()
        assert hand_json["item"]["status"] == "recovered"
        assert hand_json["lost_item"]["status"] == "recovered"
        assert hand_json["cleaned_up"] is True
        assert set(hand_json["removed_item_ids"]) == {found_id, lost_id}
        assert hand_json["recovery_record"]["recovery_status"] == "RETURNED_TO_OWNER"
        assert hand_json["recovery_record"]["handover_confirmed"] is True

        # Active reports, match reviews, notifications & unreferenced images removed; duplicate rejected
        assert fake_items.get_by_id(found_id) is None
        assert fake_items.get_by_id(lost_id) is None
        assert len(fake_storage.deleted_urls) >= 2
        assert (await client.get("/items/my", headers=hdr_a)).json() == []
        assert (await client.get("/student/matches", headers=hdr_a)).json() == []
        assert (
            await client.post(
                f"/investigator/handover/{found_id}",
                headers=hdr_inv,
                json={"lost_item_id": lost_id},
            )
        ).status_code == 404

        rec_ledger = (await client.get("/investigator/recovery", headers=hdr_inv)).json()["recovered_items"]
        assert len(rec_ledger) == 1
        rec_raw = json.dumps(rec_ledger)
        assert "RETURNED_TO_OWNER" in rec_raw
        assert "Blue tape" not in rec_raw and "alice@campus.edu" not in rec_raw

        # 9. Dedicated /auth/admin/login with PBKDF2-hashed dev credentials + strict student/admin boundaries
        assert (
            await client.post("/auth/admin/login", json={"username": "parthu", "password": "wrong"})
        ).status_code == 401

        r_dev_adm = await client.post(
            "/auth/admin/login", json={"username": "parthu", "password": "12345"}
        )
        assert r_dev_adm.status_code == 200
        adm_json = r_dev_adm.json()
        assert adm_json["authenticated"] is True
        assert adm_json["role"] == "admin"
        assert adm_json["must_change_password"] is True
        admin_cookie = r_dev_adm.cookies.get("findly_admin_session")
        assert admin_cookie

        # Cookie-based admin session works without Authorization header
        r_adm_sess = await client.get("/auth/admin/session")
        assert r_adm_sess.status_code == 200
        assert r_adm_sess.json()["authenticated"] is True
        assert r_adm_sess.json()["role"] == "admin"

        # Invalid/expired session cookie or header returns 401
        assert (
            await client.get(
                "/auth/admin/session",
                cookies={"findly_admin_session": "invalid.token.value"},
            )
        ).status_code == 401

        # Logout clears HttpOnly admin session cookie and invalidates subsequent /auth/admin/session
        r_adm_logout = await client.post("/auth/admin/logout")
        assert r_adm_logout.status_code == 200
        assert r_adm_logout.json()["logged_out"] is True
        client.cookies.clear()
        assert (await client.get("/auth/admin/session")).status_code == 401

        hdr_adm = {"Authorization": f"Bearer {adm_json['access_token']}"}

        # Admin cannot access student-only restricted endpoints
        assert (await client.get("/student/dashboard", headers=hdr_adm)).status_code == 403
        assert (await client.get("/student/matches", headers=hdr_adm)).status_code == 403

        # Unverified student token cannot access /student/dashboard or /student/matches
        unverified_tok = issue_hmac_token(
            {"role": "student", "sub": "unverified-1", "student_key": "unv@campus.edu", "account_verified": False},
            test_settings,
        )["access_token"]
        assert (
            await client.get("/student/dashboard", headers={"Authorization": f"Bearer {unverified_tok}"})
        ).status_code == 403

        r_users = await client.get("/admin/users", headers=hdr_adm)
        assert r_users.status_code == 200
        assert len(r_users.json()) >= 2
        r_prom = await client.patch(
            "/admin/users/bob@campus.edu/role",
            headers=hdr_adm,
            json={"role": "investigator"},
        )
        assert r_prom.status_code == 200
        assert r_prom.json()["role"] == "investigator"

        # 10. Overview Recent Campus Activity must exclude admin_login while keeping DB audit records
        r_overview2 = await client.get("/investigator/overview", headers=hdr_adm)
        assert r_overview2.status_code == 200
        recent_titles = [act.get("title") for act in r_overview2.json().get("recent_activity", [])]
        assert "admin_login" not in recent_titles
        assert any(t in ("match_approved", "recovery_confirmed") or str(t).startswith(("LOST:", "FOUND:")) for t in recent_titles)

        r_rec = await client.get("/investigator/recovery", headers=hdr_adm)
        assert r_rec.status_code == 200
        audit_actions = [a.get("action") for a in r_rec.json().get("audit_logs", [])]
        assert "admin_login" in audit_actions

        # 11. LocalAuxStore.save_item_meta must not deadlock re-entrantly
        import tempfile
        from pathlib import Path
        from app.repositories.local_aux_store import LocalAuxStore

        with tempfile.TemporaryDirectory() as tmpdir:
            aux = LocalAuxStore(Path(tmpdir) / "aux_test.db")
            aux.save_item_meta("reentrant-test", {"workflow_status": "searching"})
            aux.save_item_meta("reentrant-test", {"workflow_status": "possible_match_found"})
            assert aux.get_item_meta("reentrant-test")["workflow_status"] == "possible_match_found"

        # 12. Match Review NEEDS_REVIEW (with reason), REJECTED (preserves open items), APPROVED (not recovered)
        r_lost2 = await client.post(
            "/items",
            headers=hdr_a,
            data={
                "item_type": "lost",
                "title": "Black Earbuds Case",
                "category": "Electronics",
                "description": "Matte black wireless earbuds charging case lost in Science Block",
                "location": "Science Block",
                "reported_at": "2026-12-08T11:00:00Z",
                "reporter_name": "Student A",
                "reporter_email": "alice@campus.edu",
            },
            files={"image": ("earbuds.png", img_bytes, "image/png")},
        )
        r_found2 = await client.post(
            "/items",
            headers=hdr_b,
            data={
                "item_type": "found",
                "title": "Black Earbuds Case",
                "category": "Electronics",
                "description": "Black earbuds case found near Science Block stairs",
                "location": "Science Block",
                "reported_at": "2026-12-08T11:30:00Z",
                "private_clue": "Tiny scratch on hinge",
                "reporter_name": "Student B",
                "reporter_email": "bob@campus.edu",
            },
            files={"image": ("found_earbuds.png", img_bytes, "image/png")},
        )
        lost2_id = r_lost2.json()["id"]
        found2_id = r_found2.json()["id"]

        r_nr = await client.post(
            "/investigator/reviews",
            headers=hdr_adm,
            json={
                "lost_item_id": lost2_id,
                "found_item_id": found2_id,
                "decision": "NEEDS_REVIEW",
                "notes": "Verify serial suffix at desk",
            },
        )
        assert r_nr.status_code == 200
        assert r_nr.json()["review_status"] == "further_review"
        assert r_nr.json()["notes"] == "Verify serial suffix at desk"

        revs_after_nr = (await client.get("/investigator/reviews", headers=hdr_adm)).json()
        pair_nr = next(p for p in revs_after_nr if p["lost_item"]["id"] == lost2_id and p["found_item"]["id"] == found2_id)
        assert pair_nr["review_status"] == "further_review"
        assert pair_nr["notes"] == "Verify serial suffix at desk"
        assert pair_nr.get("human_explanation")
        assert "%" not in pair_nr["human_explanation"]

        r_rej = await client.post(
            "/investigator/reviews",
            headers=hdr_adm,
            json={"lost_item_id": lost2_id, "found_item_id": found2_id, "decision": "REJECTED"},
        )
        assert r_rej.status_code == 200
        assert r_rej.json()["review_status"] == "rejected"
        # Original items remain intact and unrecovered
        all_inv_items = (await client.get("/investigator/items", headers=hdr_adm)).json()
        assert next(x for x in all_inv_items if x["id"] == lost2_id)["status"] != "recovered"
        assert next(x for x in all_inv_items if x["id"] == found2_id)["status"] != "recovered"

        # Approve and ensure items are NOT marked recovered until verification + handover
        r_ap2 = await client.post(
            "/investigator/reviews",
            headers=hdr_adm,
            json={"lost_item_id": lost2_id, "found_item_id": found2_id, "decision": "APPROVED"},
        )
        assert r_ap2.status_code == 200
        assert r_ap2.json()["review_status"] == "approved"
        all_inv_items2 = (await client.get("/investigator/items", headers=hdr_adm)).json()
        assert next(x for x in all_inv_items2 if x["id"] == lost2_id)["status"] != "recovered"
        assert next(x for x in all_inv_items2 if x["id"] == found2_id)["status"] != "recovered"

        # 13. Automated investigations endpoint, idempotent rerun + staff ownership verification approval + overview stats
        r_inv_list = await client.get(f"/investigator/investigations?lost_item_id={lost2_id}", headers=hdr_adm)
        assert r_inv_list.status_code == 200
        inv_items = r_inv_list.json()
        assert len(inv_items) == 1
        assert inv_items[0]["candidate_count"] >= 1
        cand0 = inv_items[0]["candidates"][0]
        assert cand0["confidence_level"] in ("Strong", "Moderate", "Low")
        assert cand0["human_explanation"]
        inv_raw = json.dumps(inv_items)
        for tech_term in ("Vision Agent", "agent_trace", "RGB(", "visual_score"):
            assert tech_term not in inv_raw

        # Rerun automated investigation must not duplicate match_reviews
        before_rev_count = len(fake_workflow.list_match_reviews())
        r_rerun = await client.post(f"/investigator/investigations/{lost2_id}/run", headers=hdr_adm)
        assert r_rerun.status_code == 200
        assert len(fake_workflow.list_match_reviews()) == before_rev_count

        # Student cannot call staff ownership verification decision endpoint
        assert (
            await client.post(
                "/investigator/verification/decision",
                headers=hdr_a,
                json={"lost_item_id": lost2_id, "found_item_id": found2_id, "decision": "verified"},
            )
        ).status_code == 403

        # Staff confirms ownership verification -> enables handover and updates overview metrics
        r_vdec = await client.post(
            "/investigator/verification/decision",
            headers=hdr_adm,
            json={"lost_item_id": lost2_id, "found_item_id": found2_id, "decision": "verified"},
        )
        assert r_vdec.status_code == 200
        assert r_vdec.json()["verification_status"] == "verified"

        r_ov3 = await client.get("/investigator/overview", headers=hdr_adm)
        assert r_ov3.status_code == 200
        ov3_stats = r_ov3.json()["stats"]
        assert ov3_stats["awaiting_handovers"] >= 1
        assert "awaiting_ownership_verification" in ov3_stats
        assert ov3_stats["items_recovered"] >= 1

        # 14. Student Check for Matches across different user accounts, synonyms, no matches, auth & privacy
        img_dark = _make_image_bytes((15, 20, 25))
        r_lost_syn = await client.post(
            "/items",
            headers=hdr_a,
            data={
                "item_type": "lost",
                "title": "USB-C Power Adapter",
                "category": "Electronics",
                "description": "Missing white wall power brick lost near Hostel Lobby",
                "location": "Hostel Lobby",
                "reported_at": "2026-12-08T13:00:00Z",
                "reporter_name": "Student A",
                "reporter_email": "alice@campus.edu",
            },
            files={"image": ("adapter.png", img_bytes, "image/png")},
        )
        r_found_syn = await client.post(
            "/items",
            headers=hdr_b,
            data={
                "item_type": "found",
                "title": "Mobile Phone Charger",
                "category": "Electronics",
                "description": "Found white charger near Hostel Reception Desk",
                "location": "Hostel Lobby",
                "reported_at": "2026-12-08T13:30:00Z",
                "private_clue": "Faint green sticker inside prong",
                "reporter_name": "Student B Secret",
                "reporter_email": "secret-bob@campus.edu",
                "reporter_phone": "+919999888877",
            },
            files={"image": ("charger_found.png", img_bytes, "image/png")},
        )
        lost_syn_id = r_lost_syn.json()["id"]
        found_syn_id = r_found_syn.json()["id"]

        # Unauthenticated / wrong-student requests rejected cleanly
        assert (await client.get(f"/matches/{lost_syn_id}")).status_code == 401
        assert (await client.get(f"/matches/{lost_syn_id}", headers=hdr_b)).status_code == 403

        # Student A checks for matches -> finds Student B's found report without private clues/contact
        rev_count_before = len(fake_workflow.list_match_reviews())
        r_chk1 = await client.get(f"/matches/{lost_syn_id}", headers=hdr_a)
        assert r_chk1.status_code == 200
        chk1 = r_chk1.json()
        assert chk1["status"] == "matches_found"
        matched_ids = [m["item"]["id"] for m in chk1["matches"]]
        assert found_syn_id in matched_ids
        assert chk1["matches"][0]["confidence_level"] in ("Strong", "Moderate", "Low")
        assert chk1["matches"][0]["human_explanation"]
        chk_raw = json.dumps(chk1)
        for priv in ("Faint green sticker", "secret-bob@campus.edu", "+919999888877", "Student B Secret"):
            assert priv not in chk_raw

        # Repeating Check for Matches does not duplicate match_reviews
        assert (await client.get(f"/matches/{lost_syn_id}", headers=hdr_a)).status_code == 200
        assert len(fake_workflow.list_match_reviews()) == rev_count_before

        # Completely unrelated item with no matching found report -> clean empty state
        r_lost_none = await client.post(
            "/items",
            headers=hdr_a,
            data={
                "item_type": "lost",
                "title": "Antique Brass Sextant",
                "category": "Other",
                "description": "Heavy brass maritime instrument in wooden box",
                "location": "Observatory Roof",
                "reported_at": "2026-12-01T08:00:00Z",
                "reporter_name": "Student A",
                "reporter_email": "alice@campus.edu",
            },
            files={"image": ("watch.png", img_dark, "image/png")},
        )
        r_none = await client.get(f"/matches/{r_lost_none.json()['id']}", headers=hdr_a)
        assert r_none.status_code == 200
        assert r_none.json()["status"] == "no_matches"
        assert r_none.json()["matches"] == []

        # 15. Recovery cleanup failure rolls back status, preserves unrelated items, and allows retry
        unrelated_id = r_lost_none.json()["id"]
        fake_items.fail_next_delete = True
        r_fail_hand = await client.post(
            f"/investigator/handover/{found2_id}",
            headers=hdr_adm,
            json={"lost_item_id": lost2_id},
        )
        assert r_fail_hand.status_code == 502
        # Active reports rolled back cleanly (still unrecovered and still present)
        assert fake_items.get_by_id(found2_id)["status"] != "recovered"
        assert fake_items.get_by_id(lost2_id)["status"] != "recovered"

        # Retry succeeds and leaves unrelated item untouched
        r_retry_hand = await client.post(
            f"/investigator/handover/{found2_id}",
            headers=hdr_adm,
            json={"lost_item_id": lost2_id},
        )
        assert r_retry_hand.status_code == 200
        assert fake_items.get_by_id(found2_id) is None
        assert fake_items.get_by_id(lost2_id) is None
        assert fake_items.get_by_id(unrelated_id) is not None


def test_full_workflow():
    asyncio.run(_run_full_workflow())


if __name__ == "__main__":
    print("Running test_tampered_user_metadata_role_is_ignored...", flush=True)
    test_tampered_user_metadata_role_is_ignored()
    print("Running test_pbkdf2_password_hashing...", flush=True)
    test_pbkdf2_password_hashing()
    print("Running test_supabase_headers_key_modes...", flush=True)
    test_supabase_headers_key_modes()
    print("Running test_full_workflow...", flush=True)
    test_full_workflow()
    print("ALL SUPABASE AUTH, RBAC, ADMIN LOGIN & VERIFICATION TESTS PASSED", flush=True)
