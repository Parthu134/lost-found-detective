from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
from typing import Any, Optional
import uuid

# Keep SQLite fallback outside backend/ so uvicorn --reload never restarts mid-request
_DB_PATH = Path(tempfile.gettempdir()) / "findly_aux_state.db"
# Re-entrant lock prevents self-deadlock if a helper method is called while holding _LOCK
_LOCK = threading.RLock()


class LocalAuxStore:
    """SQLite persistence fallback used only when migration 002 tables/columns are not yet applied in Supabase."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = db_path or _DB_PATH
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with _LOCK, closing(self._conn()) as conn, conn:
            conn.executescript(
                """
                create table if not exists item_meta (
                  item_id text primary key,
                  data_json text not null
                );
                create table if not exists profiles (
                  id text primary key,
                  student_key text unique not null,
                  data_json text not null
                );
                create table if not exists match_reviews (
                  id text primary key,
                  pair_key text unique not null,
                  data_json text not null
                );
                create table if not exists notifications (
                  id text primary key,
                  match_id text not null,
                  created_at text not null,
                  data_json text not null
                );
                create table if not exists audit_logs (
                  id text primary key,
                  created_at text not null,
                  data_json text not null
                );
                create table if not exists recovery_records (
                  id text primary key,
                  recovery_ref text unique not null,
                  recovered_at text not null,
                  data_json text not null
                );
                """
            )

    def save_item_meta(self, item_id: str, meta: dict[str, Any]) -> None:
        with _LOCK, closing(self._conn()) as conn, conn:
            row = conn.execute(
                "select data_json from item_meta where item_id = ?", (item_id,)
            ).fetchone()
            existing = json.loads(row["data_json"]) if row else {}
            merged = {**existing, **{k: v for k, v in meta.items() if v is not None}}
            conn.execute(
                "insert or replace into item_meta (item_id, data_json) values (?, ?)",
                (item_id, json.dumps(merged)),
            )

    def get_item_meta(self, item_id: str) -> dict[str, Any]:
        with _LOCK, closing(self._conn()) as conn:
            row = conn.execute(
                "select data_json from item_meta where item_id = ?", (item_id,)
            ).fetchone()
            return json.loads(row["data_json"]) if row else {}

    def get_all_item_meta(self) -> dict[str, dict[str, Any]]:
        with _LOCK, closing(self._conn()) as conn:
            rows = conn.execute("select item_id, data_json from item_meta").fetchall()
            return {r["item_id"]: json.loads(r["data_json"]) for r in rows}

    def upsert_profile(self, student_key: str, payload: dict[str, Any]) -> dict[str, Any]:
        with _LOCK, closing(self._conn()) as conn, conn:
            row = conn.execute(
                "select id, data_json from profiles where student_key = ?", (student_key,)
            ).fetchone()
            if row:
                data = {**json.loads(row["data_json"]), **payload, "id": row["id"], "student_key": student_key}
                conn.execute(
                    "update profiles set data_json = ? where id = ?",
                    (json.dumps(data), row["id"]),
                )
                return data
            pid = str(uuid.uuid4())
            data = {**payload, "id": pid, "student_key": student_key}
            conn.execute(
                "insert into profiles (id, student_key, data_json) values (?, ?, ?)",
                (pid, student_key, json.dumps(data)),
            )
            return data

    def get_profile_by_key(self, student_key: str) -> Optional[dict[str, Any]]:
        with _LOCK, closing(self._conn()) as conn:
            row = conn.execute(
                "select data_json from profiles where student_key = ?", (student_key,)
            ).fetchone()
            return json.loads(row["data_json"]) if row else None

    def get_profile_by_user_id(self, user_id: str) -> Optional[dict[str, Any]]:
        with _LOCK, closing(self._conn()) as conn:
            rows = conn.execute("select data_json from profiles").fetchall()
            for r in rows:
                data = json.loads(r["data_json"])
                if str(data.get("user_id")) == str(user_id):
                    return data
            return None

    def list_profiles(self) -> list[dict[str, Any]]:
        with _LOCK, closing(self._conn()) as conn:
            rows = conn.execute("select data_json from profiles").fetchall()
            return [json.loads(r["data_json"]) for r in rows]

    def upsert_review(self, lost_id: str, found_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        pair_key = f"{lost_id}:{found_id}"
        with _LOCK, closing(self._conn()) as conn, conn:
            row = conn.execute(
                "select id, data_json from match_reviews where pair_key = ?", (pair_key,)
            ).fetchone()
            if row:
                data = {**json.loads(row["data_json"]), **payload, "id": row["id"]}
                conn.execute(
                    "update match_reviews set data_json = ? where id = ?",
                    (json.dumps(data), row["id"]),
                )
                return data
            rid = str(uuid.uuid4())
            data = {"id": rid, "lost_item_id": lost_id, "found_item_id": found_id, **payload}
            conn.execute(
                "insert into match_reviews (id, pair_key, data_json) values (?, ?, ?)",
                (rid, pair_key, json.dumps(data)),
            )
            return data

    def list_reviews(self) -> list[dict[str, Any]]:
        with _LOCK, closing(self._conn()) as conn:
            rows = conn.execute("select data_json from match_reviews").fetchall()
            return [json.loads(r["data_json"]) for r in rows]

    def get_review(self, lost_id: str, found_id: str) -> Optional[dict[str, Any]]:
        pair_key = f"{lost_id}:{found_id}"
        with _LOCK, closing(self._conn()) as conn:
            row = conn.execute(
                "select data_json from match_reviews where pair_key = ?", (pair_key,)
            ).fetchone()
            return json.loads(row["data_json"]) if row else None

    def insert_notification(self, payload: dict[str, Any]) -> dict[str, Any]:
        nid = str(uuid.uuid4())
        data = {"id": nid, **payload}
        with _LOCK, closing(self._conn()) as conn, conn:
            conn.execute(
                "insert into notifications (id, match_id, created_at, data_json) values (?, ?, ?, ?)",
                (nid, data.get("match_id", ""), data.get("created_at", ""), json.dumps(data)),
            )
        return data

    def list_notifications(self, match_id: Optional[str] = None) -> list[dict[str, Any]]:
        with _LOCK, closing(self._conn()) as conn:
            if match_id:
                rows = conn.execute(
                    "select data_json from notifications where match_id = ? order by created_at desc",
                    (match_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "select data_json from notifications order by created_at desc limit 100"
                ).fetchall()
            return [json.loads(r["data_json"]) for r in rows]

    def insert_audit(self, payload: dict[str, Any]) -> dict[str, Any]:
        aid = str(uuid.uuid4())
        data = {"id": aid, **payload}
        with _LOCK, closing(self._conn()) as conn, conn:
            conn.execute(
                "insert into audit_logs (id, created_at, data_json) values (?, ?, ?)",
                (aid, data.get("created_at", ""), json.dumps(data)),
            )
        return data

    def list_audits(self, limit: int = 50) -> list[dict[str, Any]]:
        with _LOCK, closing(self._conn()) as conn:
            rows = conn.execute(
                "select data_json from audit_logs order by created_at desc limit ?", (limit,)
            ).fetchall()
            return [json.loads(r["data_json"]) for r in rows]

    def delete_item_meta(self, item_ids: list[str]) -> None:
        if not item_ids:
            return
        with _LOCK, closing(self._conn()) as conn, conn:
            placeholders = ",".join("?" for _ in item_ids)
            conn.execute(f"delete from item_meta where item_id in ({placeholders})", tuple(item_ids))

    def delete_reviews_for_items(self, item_ids: list[str]) -> None:
        if not item_ids:
            return
        id_set = {str(x) for x in item_ids}
        with _LOCK, closing(self._conn()) as conn, conn:
            rows = conn.execute("select id, data_json from match_reviews").fetchall()
            to_del = [
                r["id"]
                for r in rows
                if str(json.loads(r["data_json"]).get("lost_item_id")) in id_set
                or str(json.loads(r["data_json"]).get("found_item_id")) in id_set
            ]
            if to_del:
                placeholders = ",".join("?" for _ in to_del)
                conn.execute(f"delete from match_reviews where id in ({placeholders})", tuple(to_del))

    def delete_notifications_for_items(self, item_ids: list[str]) -> None:
        if not item_ids:
            return
        id_set = {str(x) for x in item_ids}
        with _LOCK, closing(self._conn()) as conn, conn:
            rows = conn.execute("select id, data_json from notifications").fetchall()
            to_del = [
                r["id"]
                for r in rows
                if str(json.loads(r["data_json"]).get("lost_item_id")) in id_set
                or str(json.loads(r["data_json"]).get("found_item_id")) in id_set
            ]
            if to_del:
                placeholders = ",".join("?" for _ in to_del)
                conn.execute(f"delete from notifications where id in ({placeholders})", tuple(to_del))

    def insert_recovery_record(self, payload: dict[str, Any]) -> dict[str, Any]:
        rid = str(uuid.uuid4())
        ref = payload.get("recovery_ref") or f"REC-{rid[:8].upper()}"
        data = {"id": rid, "recovery_ref": ref, **payload}
        with _LOCK, closing(self._conn()) as conn, conn:
            conn.execute(
                "insert or replace into recovery_records (id, recovery_ref, recovered_at, data_json) values (?, ?, ?, ?)",
                (rid, ref, data.get("recovered_at", ""), json.dumps(data)),
            )
        return data

    def list_recovery_records(self, limit: int = 50) -> list[dict[str, Any]]:
        with _LOCK, closing(self._conn()) as conn:
            rows = conn.execute(
                "select data_json from recovery_records order by recovered_at desc limit ?", (limit,)
            ).fetchall()
            return [json.loads(r["data_json"]) for r in rows]
