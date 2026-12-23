"""SQLite WAL persistence layer for the Personal Command Center."""

from __future__ import annotations

import json
import pathlib
import sqlite3
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

MANILA_TZ = ZoneInfo("Asia/Manila")
DEFAULT_DB_PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "command_center.db"

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sync_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    status TEXT NOT NULL,
    counts_json TEXT NOT NULL DEFAULT '{}',
    error TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS emails (
    id TEXT PRIMARY KEY,
    account TEXT NOT NULL,
    account_label TEXT NOT NULL,
    thread_id TEXT NOT NULL,
    sender_name TEXT NOT NULL,
    sender_email TEXT NOT NULL,
    subject TEXT NOT NULL,
    snippet TEXT NOT NULL,
    received_at TEXT NOT NULL,
    received_ts INTEGER NOT NULL,
    is_unread INTEGER NOT NULL DEFAULT 0,
    category TEXT NOT NULL,
    subject_tag TEXT NOT NULL,
    priority TEXT NOT NULL,
    priority_score INTEGER NOT NULL DEFAULT 0,
    due_hint TEXT NOT NULL DEFAULT '',
    gmail_url TEXT NOT NULL,
    labels_json TEXT NOT NULL DEFAULT '[]',
    raw_synced_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS calendar_events (
    id TEXT PRIMARY KEY,
    calendar_id TEXT NOT NULL,
    calendar_name TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL DEFAULT '',
    start_iso TEXT NOT NULL,
    end_iso TEXT NOT NULL,
    start_ts INTEGER NOT NULL,
    is_all_day INTEGER NOT NULL DEFAULT 0,
    event_type TEXT NOT NULL,
    subject_tag TEXT NOT NULL,
    html_link TEXT NOT NULL DEFAULT '',
    raw_synced_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS drive_files (
    id TEXT PRIMARY KEY,
    account TEXT NOT NULL,
    account_label TEXT NOT NULL,
    name TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    modified_time TEXT NOT NULL,
    modified_ts INTEGER NOT NULL,
    source_label TEXT NOT NULL,
    file_kind TEXT NOT NULL,
    subject_tag TEXT NOT NULL,
    web_url TEXT NOT NULL,
    first_seen_sync_id INTEGER NOT NULL,
    last_modified_seen TEXT NOT NULL,
    is_new INTEGER NOT NULL DEFAULT 0,
    raw_synced_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS studio_artifacts (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    subject_tag TEXT NOT NULL,
    file_path TEXT NOT NULL,
    drive_url TEXT NOT NULL DEFAULT '',
    modified_time TEXT NOT NULL,
    summary_text TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS item_triage (
    item_type TEXT NOT NULL,
    item_id TEXT NOT NULL,
    pinned INTEGER NOT NULL DEFAULT 0,
    done INTEGER NOT NULL DEFAULT 0,
    irrelevant INTEGER NOT NULL DEFAULT 0,
    hidden INTEGER NOT NULL DEFAULT 0,
    snoozed_until TEXT,
    note TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL,
    PRIMARY KEY (item_type, item_id)
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    subject_tag TEXT NOT NULL DEFAULT 'General',
    source_type TEXT DEFAULT '',
    source_id TEXT DEFAULT '',
    source_url TEXT DEFAULT '',
    due_date TEXT DEFAULT '',
    priority TEXT NOT NULL DEFAULT 'medium',
    est_minutes INTEGER NOT NULL DEFAULT 0,
    scheduled_start TEXT NOT NULL DEFAULT '',
    completed INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS custom_deadlines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    subject_tag TEXT NOT NULL DEFAULT 'General',
    target_iso TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'exam',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS focus_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_tag TEXT NOT NULL DEFAULT 'General',
    duration_min INTEGER NOT NULL,
    mode TEXT NOT NULL DEFAULT 'pomodoro',
    completed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    subject_tag TEXT NOT NULL DEFAULT 'General',
    source_type TEXT NOT NULL DEFAULT 'manual',
    source_id TEXT NOT NULL DEFAULT '',
    target_iso TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS goal_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    goal_id INTEGER NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    completed INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS dismissed_goals (
    source_type TEXT NOT NULL,
    source_id TEXT NOT NULL,
    dismissed_at TEXT NOT NULL,
    PRIMARY KEY (source_type, source_id)
);

CREATE TABLE IF NOT EXISTS habits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    icon TEXT NOT NULL DEFAULT '✓',
    sort_order INTEGER NOT NULL DEFAULT 0,
    archived INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS habit_logs (
    habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    PRIMARY KEY (habit_id, day)
);

CREATE TABLE IF NOT EXISTS daily_rituals (
    day TEXT NOT NULL,
    kind TEXT NOT NULL,
    intention TEXT NOT NULL DEFAULT '',
    study_target_min INTEGER NOT NULL DEFAULT 120,
    win_note TEXT NOT NULL DEFAULT '',
    completed_at TEXT NOT NULL,
    PRIMARY KEY (day, kind)
);

CREATE INDEX IF NOT EXISTS idx_emails_score ON emails(priority_score DESC, received_ts DESC);
CREATE INDEX IF NOT EXISTS idx_events_start ON calendar_events(start_ts ASC);
CREATE INDEX IF NOT EXISTS idx_drive_mod ON drive_files(is_new DESC, modified_ts DESC);
CREATE INDEX IF NOT EXISTS idx_goal_tasks_goal ON goal_tasks(goal_id, sort_order ASC, id ASC);
"""


def now_manila_iso() -> str:
    return datetime.now(MANILA_TZ).isoformat()


class Database:
    """Thread-safe helper around SQLite WAL storage."""

    def __init__(self, db_path: pathlib.Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = pathlib.Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA_SQL)
            cols = {r["name"] for r in conn.execute("PRAGMA table_info(item_triage)").fetchall()}
            if "irrelevant" not in cols:
                conn.execute("ALTER TABLE item_triage ADD COLUMN irrelevant INTEGER NOT NULL DEFAULT 0")
            if "hidden" not in cols:
                conn.execute("ALTER TABLE item_triage ADD COLUMN hidden INTEGER NOT NULL DEFAULT 0")
            task_cols = {r["name"] for r in conn.execute("PRAGMA table_info(tasks)").fetchall()}
            if "est_minutes" not in task_cols:
                conn.execute("ALTER TABLE tasks ADD COLUMN est_minutes INTEGER NOT NULL DEFAULT 0")
            if "scheduled_start" not in task_cols:
                conn.execute("ALTER TABLE tasks ADD COLUMN scheduled_start TEXT NOT NULL DEFAULT ''")
            habit_count = conn.execute("SELECT COUNT(*) FROM habits").fetchone()[0]
            if habit_count == 0:
                now_iso = now_manila_iso()
                defaults = [("Anki", "🧠", 0), ("Pre-Read", "📖", 1), ("Hydrate", "💧", 2), ("Sleep 7h", "😴", 3)]
                conn.executemany(
                    "INSERT INTO habits (name, icon, sort_order, archived, created_at) VALUES (?, ?, ?, 0, ?)",
                    [(n, ic, idx, now_iso) for n, ic, idx in defaults],
                )

    def start_sync_run(self) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO sync_runs (started_at, status) VALUES (?, ?)",
                (now_manila_iso(), "running"),
            )
            return int(cur.lastrowid)

    def finish_sync_run(
        self,
        sync_id: int,
        status: str,
        counts: dict[str, Any],
        error: str = "",
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE sync_runs
                SET completed_at = ?, status = ?, counts_json = ?, error = ?
                WHERE id = ?
                """,
                (now_manila_iso(), status, json.dumps(counts), error, sync_id),
            )

    def replace_emails(self, rows: list[dict[str, Any]]) -> int:
        with self.connect() as conn:
            conn.execute("DELETE FROM emails")
            conn.executemany(
                """
                INSERT OR REPLACE INTO emails (
                    id, account, account_label, thread_id, sender_name, sender_email,
                    subject, snippet, received_at, received_ts, is_unread, category,
                    subject_tag, priority, priority_score, due_hint, gmail_url,
                    labels_json, raw_synced_at
                ) VALUES (
                    :id, :account, :account_label, :thread_id, :sender_name, :sender_email,
                    :subject, :snippet, :received_at, :received_ts, :is_unread, :category,
                    :subject_tag, :priority, :priority_score, :due_hint, :gmail_url,
                    :labels_json, :raw_synced_at
                )
                """,
                rows,
            )
        return len(rows)

    def replace_emails_for_account(self, account: str, rows: list[dict[str, Any]]) -> int:
        with self.connect() as conn:
            conn.execute("DELETE FROM emails WHERE account = ?", (account,))
            if rows:
                conn.executemany(
                    """
                    INSERT OR REPLACE INTO emails (
                        id, account, account_label, thread_id, sender_name, sender_email,
                        subject, snippet, received_at, received_ts, is_unread, category,
                        subject_tag, priority, priority_score, due_hint, gmail_url,
                        labels_json, raw_synced_at
                    ) VALUES (
                        :id, :account, :account_label, :thread_id, :sender_name, :sender_email,
                        :subject, :snippet, :received_at, :received_ts, :is_unread, :category,
                        :subject_tag, :priority, :priority_score, :due_hint, :gmail_url,
                        :labels_json, :raw_synced_at
                    )
                    """,
                    rows,
                )
        return len(rows)

    def replace_calendar_events(self, rows: list[dict[str, Any]]) -> int:
        with self.connect() as conn:
            conn.execute("DELETE FROM calendar_events")
            conn.executemany(
                """
                INSERT OR REPLACE INTO calendar_events (
                    id, calendar_id, calendar_name, title, description, location,
                    start_iso, end_iso, start_ts, is_all_day, event_type,
                    subject_tag, html_link, raw_synced_at
                ) VALUES (
                    :id, :calendar_id, :calendar_name, :title, :description, :location,
                    :start_iso, :end_iso, :start_ts, :is_all_day, :event_type,
                    :subject_tag, :html_link, :raw_synced_at
                )
                """,
                rows,
            )
        return len(rows)

    def sync_drive_files(self, rows: list[dict[str, Any]], sync_id: int) -> tuple[int, int]:
        """Upsert Drive files while tracking NEW drops vs prior sync runs."""
        now_ts = int(datetime.now(MANILA_TZ).timestamp())
        recent_cutoff = now_ts - 48 * 3600
        with self.connect() as conn:
            existing = {
                r["id"]: dict(r)
                for r in conn.execute(
                    "SELECT id, first_seen_sync_id, last_modified_seen FROM drive_files"
                ).fetchall()
            }
            had_prior_files = len(existing) > 0
            prepared: list[dict[str, Any]] = []
            new_count = 0
            for item in rows:
                prev = existing.get(item["id"])
                if prev is None:
                    first_seen = sync_id
                    is_new = 1 if (had_prior_files or item["modified_ts"] >= recent_cutoff) else 0
                else:
                    first_seen = int(prev["first_seen_sync_id"])
                    is_new = 1 if item["modified_time"] != prev["last_modified_seen"] else 0
                if is_new:
                    new_count += 1
                row = dict(item)
                row["first_seen_sync_id"] = first_seen
                row["last_modified_seen"] = item["modified_time"]
                row["is_new"] = is_new
                prepared.append(row)

            conn.execute("DELETE FROM drive_files")
            conn.executemany(
                """
                INSERT OR REPLACE INTO drive_files (
                    id, account, account_label, name, mime_type, modified_time,
                    modified_ts, source_label, file_kind, subject_tag, web_url,
                    first_seen_sync_id, last_modified_seen, is_new, raw_synced_at
                ) VALUES (
                    :id, :account, :account_label, :name, :mime_type, :modified_time,
                    :modified_ts, :source_label, :file_kind, :subject_tag, :web_url,
                    :first_seen_sync_id, :last_modified_seen, :is_new, :raw_synced_at
                )
                """,
                prepared,
            )
        return len(prepared), new_count

    def replace_studio_artifacts(self, rows: list[dict[str, Any]]) -> int:
        with self.connect() as conn:
            conn.execute("DELETE FROM studio_artifacts")
            conn.executemany(
                """
                INSERT OR REPLACE INTO studio_artifacts (
                    id, kind, title, subject_tag, file_path, drive_url,
                    modified_time, summary_text
                ) VALUES (
                    :id, :kind, :title, :subject_tag, :file_path, :drive_url,
                    :modified_time, :summary_text
                )
                """,
                rows,
            )
        return len(rows)

    def upsert_triage(
        self,
        item_type: str,
        item_id: str,
        pinned: int | None = None,
        done: int | None = None,
        irrelevant: int | None = None,
        hidden: int | None = None,
        snoozed_until: str | None = None,
        clear_snooze: bool = False,
        note: str | None = None,
    ) -> dict[str, Any]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM item_triage WHERE item_type = ? AND item_id = ?",
                (item_type, item_id),
            ).fetchone()
            curr = dict(row) if row else {
                "item_type": item_type,
                "item_id": item_id,
                "pinned": 0,
                "done": 0,
                "irrelevant": 0,
                "hidden": 0,
                "snoozed_until": None,
                "note": "",
            }
            if pinned is not None:
                curr["pinned"] = int(bool(pinned))
            if done is not None:
                curr["done"] = int(bool(done))
            if irrelevant is not None:
                curr["irrelevant"] = int(bool(irrelevant))
            if hidden is not None:
                curr["hidden"] = int(bool(hidden))
            if clear_snooze:
                curr["snoozed_until"] = None
            elif snoozed_until is not None:
                curr["snoozed_until"] = snoozed_until
            if note is not None:
                curr["note"] = note
            curr["updated_at"] = now_manila_iso()
            conn.execute(
                """
                INSERT INTO item_triage (
                    item_type, item_id, pinned, done, irrelevant, hidden, snoozed_until, note, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(item_type, item_id) DO UPDATE SET
                    pinned = excluded.pinned,
                    done = excluded.done,
                    irrelevant = excluded.irrelevant,
                    hidden = excluded.hidden,
                    snoozed_until = excluded.snoozed_until,
                    note = excluded.note,
                    updated_at = excluded.updated_at
                """,
                (
                    curr["item_type"],
                    curr["item_id"],
                    curr["pinned"],
                    curr["done"],
                    curr["irrelevant"],
                    curr["hidden"],
                    curr["snoozed_until"],
                    curr["note"],
                    curr["updated_at"],
                ),
            )
            return curr

    def bulk_action(self, items: list[dict[str, str]], action: str) -> int:
        """Apply bulk action (irrelevant, restore, done, pin, delete) across mixed item types."""
        table_map = {
            "email": "emails",
            "drive": "drive_files",
            "event": "calendar_events",
            "studio": "studio_artifacts",
        }
        affected = 0
        now = now_manila_iso()
        with self.connect() as conn:
            for entry in items:
                itype = entry.get("item_type", "")
                iid = str(entry.get("item_id", ""))
                if not itype or not iid:
                    continue

                if itype == "task":
                    try:
                        tid = int(iid)
                    except ValueError:
                        continue
                    if action == "delete":
                        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (tid,))
                        affected += cur.rowcount
                    elif action == "done":
                        cur = conn.execute(
                            "UPDATE tasks SET completed = 1, completed_at = ? WHERE id = ?",
                            (now, tid),
                        )
                        affected += cur.rowcount
                    continue

                if itype == "deadline":
                    if action == "delete":
                        try:
                            did = int(iid)
                        except ValueError:
                            continue
                        cur = conn.execute("DELETE FROM custom_deadlines WHERE id = ?", (did,))
                        affected += cur.rowcount
                    continue

                if itype not in table_map:
                    continue

                row = conn.execute(
                    "SELECT * FROM item_triage WHERE item_type = ? AND item_id = ?",
                    (itype, iid),
                ).fetchone()
                curr = dict(row) if row else {
                    "pinned": 0,
                    "done": 0,
                    "irrelevant": 0,
                    "hidden": 0,
                    "snoozed_until": None,
                    "note": "",
                }
                if action == "irrelevant":
                    curr["irrelevant"] = 1
                    curr["done"] = 0
                elif action == "restore":
                    curr["irrelevant"] = 0
                    curr["done"] = 0
                    curr["hidden"] = 0
                elif action == "done":
                    curr["done"] = 1
                elif action == "pin":
                    curr["pinned"] = 1
                elif action == "delete":
                    curr["hidden"] = 1
                    conn.execute(f"DELETE FROM {table_map[itype]} WHERE id = ?", (iid,))
                else:
                    continue

                conn.execute(
                    """
                    INSERT INTO item_triage (
                        item_type, item_id, pinned, done, irrelevant, hidden, snoozed_until, note, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(item_type, item_id) DO UPDATE SET
                        pinned = excluded.pinned,
                        done = excluded.done,
                        irrelevant = excluded.irrelevant,
                        hidden = excluded.hidden,
                        snoozed_until = excluded.snoozed_until,
                        note = excluded.note,
                        updated_at = excluded.updated_at
                    """,
                    (
                        itype,
                        iid,
                        curr["pinned"],
                        curr["done"],
                        curr["irrelevant"],
                        curr["hidden"],
                        curr["snoozed_until"],
                        curr["note"],
                        now,
                    ),
                )
                affected += 1
        return affected

    def list_tasks(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM tasks ORDER BY completed ASC, CASE priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END, id DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    def create_task(
        self,
        title: str,
        subject_tag: str = "General",
        source_type: str = "",
        source_id: str = "",
        source_url: str = "",
        due_date: str = "",
        priority: str = "medium",
        est_minutes: int = 0,
        scheduled_start: str = "",
    ) -> dict[str, Any]:
        created = now_manila_iso()
        est = max(0, min(480, int(est_minutes or 0)))
        slot = str(scheduled_start or "").strip()[:5]
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO tasks (
                    title, subject_tag, source_type, source_id, source_url,
                    due_date, priority, est_minutes, scheduled_start, completed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (title, subject_tag, source_type, source_id, source_url, due_date, priority, est, slot, created),
            )
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
            return dict(row)

    def update_task(self, task_id: int, fields: dict[str, Any]) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            if not row:
                return None
            curr = dict(row)
            if "title" in fields and fields["title"] is not None:
                curr["title"] = str(fields["title"]).strip()
            if "subject_tag" in fields and fields["subject_tag"] is not None:
                curr["subject_tag"] = str(fields["subject_tag"])
            if "priority" in fields and fields["priority"] is not None:
                curr["priority"] = str(fields["priority"])
            if "due_date" in fields and fields["due_date"] is not None:
                curr["due_date"] = str(fields["due_date"])
            if "est_minutes" in fields and fields["est_minutes"] is not None:
                curr["est_minutes"] = max(0, min(480, int(fields["est_minutes"])))
            if "scheduled_start" in fields and fields["scheduled_start"] is not None:
                curr["scheduled_start"] = str(fields["scheduled_start"]).strip()[:5]
            if "completed" in fields and fields["completed"] is not None:
                completed = 1 if fields["completed"] else 0
                curr["completed"] = completed
                curr["completed_at"] = now_manila_iso() if completed else None
            conn.execute(
                """
                UPDATE tasks
                SET title = ?, subject_tag = ?, priority = ?, due_date = ?, est_minutes = ?, scheduled_start = ?, completed = ?, completed_at = ?
                WHERE id = ?
                """,
                (
                    curr["title"],
                    curr["subject_tag"],
                    curr["priority"],
                    curr["due_date"],
                    curr.get("est_minutes", 0),
                    curr.get("scheduled_start", ""),
                    curr["completed"],
                    curr["completed_at"],
                    task_id,
                ),
            )
            updated = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            return dict(updated)

    def delete_task(self, task_id: int) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cur.rowcount > 0

    def list_deadlines(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM custom_deadlines ORDER BY target_iso ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def create_deadline(
        self,
        title: str,
        target_iso: str,
        subject_tag: str = "General",
        kind: str = "exam",
        notes: str = "",
    ) -> dict[str, Any]:
        created = now_manila_iso()
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO custom_deadlines (title, subject_tag, target_iso, kind, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (title, subject_tag, target_iso, kind, notes, created),
            )
            row = conn.execute("SELECT * FROM custom_deadlines WHERE id = ?", (cur.lastrowid,)).fetchone()
            return dict(row)

    def delete_deadline(self, deadline_id: int) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM custom_deadlines WHERE id = ?", (deadline_id,))
            return cur.rowcount > 0

    def log_focus_session(
        self,
        duration_min: int,
        subject_tag: str = "General",
        mode: str = "pomodoro",
    ) -> dict[str, Any]:
        completed_at = now_manila_iso()
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO focus_sessions (subject_tag, duration_min, mode, completed_at) VALUES (?, ?, ?, ?)",
                (subject_tag, int(duration_min), mode, completed_at),
            )
            row = conn.execute("SELECT * FROM focus_sessions WHERE id = ?", (cur.lastrowid,)).fetchone()
            return dict(row)

    def get_focus_stats(self) -> dict[str, Any]:
        now = datetime.now(MANILA_TZ)
        today = now.date()
        today_str = today.isoformat()
        with self.connect() as conn:
            day_rows = conn.execute(
                """
                SELECT substr(completed_at, 1, 10) AS day,
                       COALESCE(SUM(duration_min), 0) AS minutes,
                       COUNT(*) AS sessions
                FROM focus_sessions
                GROUP BY day
                """
            ).fetchall()
            sessions = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM focus_sessions ORDER BY completed_at DESC LIMIT 30"
                ).fetchall()
            ]

        by_day: dict[str, int] = {}
        sessions_by_day: dict[str, int] = {}
        for r in day_rows:
            day = str(r["day"])
            by_day[day] = int(r["minutes"] or 0)
            sessions_by_day[day] = int(r["sessions"] or 0)

        today_minutes = by_day.get(today_str, 0)
        streak = 0
        cursor = today
        if today_minutes == 0:
            cursor = cursor - timedelta(days=1)
        while by_day.get(cursor.isoformat(), 0) > 0:
            streak += 1
            cursor = cursor - timedelta(days=1)

        daily_bars = []
        for offset in range(6, -1, -1):
            d = (today - timedelta(days=offset)).isoformat()
            daily_bars.append({"date": d, "minutes": by_day.get(d, 0)})

        # 16-week Sunday-aligned heatmap grid ending today
        days_since_sunday = (today.weekday() + 1) % 7
        start_date = today - timedelta(days=15 * 7 + days_since_sunday)
        heatmap: list[dict[str, Any]] = []
        hm_cursor = start_date
        while hm_cursor <= today:
            d_iso = hm_cursor.isoformat()
            mins = by_day.get(d_iso, 0)
            sess_cnt = sessions_by_day.get(d_iso, 0)
            if mins <= 0:
                level = 0
            elif mins < 30:
                level = 1
            elif mins < 60:
                level = 2
            elif mins < 120:
                level = 3
            else:
                level = 4
            heatmap.append({"date": d_iso, "minutes": mins, "sessions": sess_cnt, "level": level})
            hm_cursor += timedelta(days=1)

        cutoff_30 = (today - timedelta(days=30)).isoformat()
        with self.connect() as conn:
            recent_rows = conn.execute(
                "SELECT subject_tag, duration_min, completed_at FROM focus_sessions WHERE substr(completed_at, 1, 10) >= ?",
                (cutoff_30,),
            ).fetchall()

        subj_mins: dict[str, int] = {}
        subj_cnts: dict[str, int] = {}
        hourly_buckets = [0] * 24
        for r in recent_rows:
            stag = str(r["subject_tag"] or "General")
            dmin = int(r["duration_min"] or 0)
            subj_mins[stag] = subj_mins.get(stag, 0) + dmin
            subj_cnts[stag] = subj_cnts.get(stag, 0) + 1
            try:
                dt = datetime.fromisoformat(str(r["completed_at"])).astimezone(MANILA_TZ)
                hourly_buckets[dt.hour] += dmin
            except Exception:
                pass

        total_30_min = sum(subj_mins.values())
        subject_mix = [
            {
                "subject_tag": k,
                "minutes": v,
                "sessions": subj_cnts[k],
                "pct": round((v / total_30_min) * 100) if total_30_min > 0 else 0,
            }
            for k, v in sorted(subj_mins.items(), key=lambda kv: kv[1], reverse=True)[:7]
        ]

        best_h = max(range(24), key=lambda h: hourly_buckets[h])
        best_min = hourly_buckets[best_h]
        if best_min > 0:
            def _fmt_hr(h: int) -> str:
                h12 = h % 12 or 12
                ampm = "AM" if h < 12 else "PM"
                return f"{h12} {ampm}"

            peak_hour: dict[str, Any] | None = {
                "hour": best_h,
                "label": f"{_fmt_hr(best_h)} – {_fmt_hr((best_h + 1) % 24)}",
                "minutes": best_min,
            }
        else:
            peak_hour = None

        return {
            "today_minutes": today_minutes,
            "streak_days": streak,
            "daily_bars": daily_bars,
            "heatmap": heatmap,
            "heatmap_total_minutes": sum(cell["minutes"] for cell in heatmap),
            "heatmap_active_days": sum(1 for cell in heatmap if cell["minutes"] > 0),
            "sessions": sessions,
            "subject_mix": subject_mix,
            "hourly_buckets": hourly_buckets,
            "peak_hour": peak_hour,
        }

    def list_habits(self) -> list[dict[str, Any]]:
        today = datetime.now(MANILA_TZ).date()
        today_str = today.isoformat()
        with self.connect() as conn:
            habits = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM habits WHERE archived = 0 ORDER BY sort_order ASC, id ASC"
                ).fetchall()
            ]
            logs = conn.execute("SELECT habit_id, day FROM habit_logs").fetchall()
        days_by_habit: dict[int, set[str]] = {}
        for r in logs:
            days_by_habit.setdefault(int(r["habit_id"]), set()).add(str(r["day"]))
        for h in habits:
            hid = int(h["id"])
            h_days = days_by_habit.get(hid, set())
            h["completed_today"] = today_str in h_days
            streak = 0
            cursor = today if h["completed_today"] else (today - timedelta(days=1))
            while cursor.isoformat() in h_days:
                streak += 1
                cursor = cursor - timedelta(days=1)
            h["streak_days"] = streak
        return habits

    def create_habit(self, name: str, icon: str = "✓") -> dict[str, Any]:
        now_iso = now_manila_iso()
        with self.connect() as conn:
            max_order = conn.execute("SELECT COALESCE(MAX(sort_order), -1) FROM habits").fetchone()[0]
            cur = conn.execute(
                "INSERT INTO habits (name, icon, sort_order, archived, created_at) VALUES (?, ?, ?, 0, ?)",
                (name.strip(), (icon or "✓").strip()[:4], int(max_order) + 1, now_iso),
            )
            hid = int(cur.lastrowid)
        return next(h for h in self.list_habits() if h["id"] == hid)

    def delete_habit(self, habit_id: int) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
            return cur.rowcount > 0

    def toggle_habit_today(self, habit_id: int, day: str | None = None) -> dict[str, Any] | None:
        today_str = day or datetime.now(MANILA_TZ).date().isoformat()
        with self.connect() as conn:
            exists = conn.execute("SELECT 1 FROM habits WHERE id = ? AND archived = 0", (habit_id,)).fetchone()
            if not exists:
                return None
            logged = conn.execute(
                "SELECT 1 FROM habit_logs WHERE habit_id = ? AND day = ?",
                (habit_id, today_str),
            ).fetchone()
            if logged:
                conn.execute("DELETE FROM habit_logs WHERE habit_id = ? AND day = ?", (habit_id, today_str))
            else:
                conn.execute(
                    "INSERT INTO habit_logs (habit_id, day, completed_at) VALUES (?, ?, ?)",
                    (habit_id, today_str, now_manila_iso()),
                )
        return next((h for h in self.list_habits() if h["id"] == habit_id), None)

    def list_ritual_history(self, days: int = 14) -> list[dict[str, Any]]:
        limit_days = max(1, min(90, int(days or 14)))
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM daily_rituals
                ORDER BY day DESC, kind ASC
                LIMIT ?
                """,
                (limit_days * 2,),
            ).fetchall()
        grouped: dict[str, dict[str, Any]] = {}
        for r in rows:
            item = dict(r)
            day = str(item["day"])
            if day not in grouped:
                if len(grouped) >= limit_days:
                    continue
                grouped[day] = {"date": day, "morning": None, "evening": None}
            kind = str(item["kind"])
            if kind in ("morning", "evening"):
                grouped[day][kind] = item
        return list(grouped.values())

    def get_today_rituals(self) -> dict[str, Any]:
        today_str = datetime.now(MANILA_TZ).date().isoformat()
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM daily_rituals WHERE day = ?",
                (today_str,),
            ).fetchall()
            prev_row = conn.execute(
                """
                SELECT day, win_note FROM daily_rituals
                WHERE kind = 'evening' AND day < ? AND TRIM(win_note) != ''
                ORDER BY day DESC
                LIMIT 1
                """,
                (today_str,),
            ).fetchone()
        by_kind = {str(r["kind"]): dict(r) for r in rows}
        return {
            "date": today_str,
            "morning": by_kind.get("morning"),
            "evening": by_kind.get("evening"),
            "yesterday_carryover": (
                {"date": str(prev_row["day"]), "win_note": str(prev_row["win_note"])}
                if prev_row
                else None
            ),
            "history": self.list_ritual_history(14),
        }

    def save_ritual(
        self,
        kind: str,
        intention: str = "",
        study_target_min: int = 120,
        win_note: str = "",
    ) -> dict[str, Any]:
        today_str = datetime.now(MANILA_TZ).date().isoformat()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO daily_rituals (day, kind, intention, study_target_min, win_note, completed_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    today_str,
                    kind,
                    intention.strip()[:300],
                    max(15, min(720, int(study_target_min or 120))),
                    win_note.strip()[:500],
                    now_manila_iso(),
                ),
            )
        return self.get_today_rituals()

    def get_artifact(self, artifact_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM studio_artifacts WHERE id = ?",
                (artifact_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_triage_map(self) -> dict[tuple[str, str], dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM item_triage").fetchall()
            return {(r["item_type"], r["item_id"]): dict(r) for r in rows}

    def get_latest_sync(self) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM sync_runs ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if not row:
                return None
            d = dict(row)
            try:
                d["counts"] = json.loads(d.get("counts_json") or "{}")
            except Exception:
                d["counts"] = {}
            return d

    def get_all_items(self) -> dict[str, Any]:
        triage = self.get_triage_map()
        with self.connect() as conn:
            emails = [dict(r) for r in conn.execute("SELECT * FROM emails ORDER BY priority_score DESC, received_ts DESC").fetchall()]
            events = [dict(r) for r in conn.execute("SELECT * FROM calendar_events ORDER BY start_ts ASC").fetchall()]
            drive_files = [dict(r) for r in conn.execute("SELECT * FROM drive_files ORDER BY is_new DESC, modified_ts DESC").fetchall()]
            studio = [dict(r) for r in conn.execute("SELECT * FROM studio_artifacts ORDER BY modified_time DESC").fetchall()]

        def attach(item: dict[str, Any], item_type: str) -> dict[str, Any]:
            tr = triage.get((item_type, item["id"]), {})
            item["triage"] = {
                "pinned": bool(tr.get("pinned", 0)),
                "done": bool(tr.get("done", 0)),
                "irrelevant": bool(tr.get("irrelevant", 0)),
                "hidden": bool(tr.get("hidden", 0)),
                "snoozed_until": tr.get("snoozed_until"),
                "note": tr.get("note", ""),
            }
            return item

        for em in emails:
            try:
                em["labels"] = json.loads(em.get("labels_json") or "[]")
            except Exception:
                em["labels"] = []
            attach(em, "email")
        for ev in events:
            attach(ev, "event")
        for df in drive_files:
            attach(df, "drive")
        for st in studio:
            attach(st, "studio")

        emails = [em for em in emails if not em["triage"]["hidden"]]
        events = [ev for ev in events if not ev["triage"]["hidden"]]
        drive_files = [df for df in drive_files if not df["triage"]["hidden"]]
        studio = [st for st in studio if not st["triage"]["hidden"]]

        return {
            "emails": emails,
            "events": events,
            "drive_files": drive_files,
            "studio_artifacts": studio,
            "tasks": self.list_tasks(),
            "goals": self.list_goals(),
            "habits": self.list_habits(),
            "rituals": self.get_today_rituals(),
            "custom_deadlines": self.list_deadlines(),
            "focus": self.get_focus_stats(),
            "last_sync": self.get_latest_sync(),
        }

    def search(self, query: str) -> list[dict[str, Any]]:
        q = f"%{query.strip().lower()}%"
        triage = self.get_triage_map()
        def _visible(itype: str, iid: str) -> bool:
            tr = triage.get((itype, iid), {})
            return not tr.get("hidden") and not tr.get("irrelevant")

        results: list[dict[str, Any]] = []
        with self.connect() as conn:
            for r in conn.execute(
                "SELECT id, subject AS title, sender_name AS subtitle, subject_tag, gmail_url AS url FROM emails WHERE lower(subject) LIKE ? OR lower(sender_name) LIKE ? OR lower(snippet) LIKE ? OR lower(subject_tag) LIKE ? LIMIT 15",
                (q, q, q, q),
            ).fetchall():
                if _visible("email", str(r["id"])):
                    results.append({"type": "email", **dict(r)})
            for r in conn.execute(
                "SELECT id, title, start_iso AS subtitle, subject_tag, html_link AS url FROM calendar_events WHERE lower(title) LIKE ? OR lower(description) LIKE ? OR lower(subject_tag) LIKE ? LIMIT 12",
                (q, q, q),
            ).fetchall():
                if _visible("event", str(r["id"])):
                    results.append({"type": "event", **dict(r)})
            for r in conn.execute(
                "SELECT id, name AS title, source_label AS subtitle, subject_tag, web_url AS url FROM drive_files WHERE lower(name) LIKE ? OR lower(source_label) LIKE ? OR lower(subject_tag) LIKE ? LIMIT 15",
                (q, q, q),
            ).fetchall():
                if _visible("drive", str(r["id"])):
                    results.append({"type": "drive", **dict(r)})
            for r in conn.execute(
                "SELECT id, title, kind AS subtitle, subject_tag, drive_url AS url FROM studio_artifacts WHERE lower(title) LIKE ? OR lower(summary_text) LIKE ? OR lower(subject_tag) LIKE ? LIMIT 12",
                (q, q, q),
            ).fetchall():
                if _visible("studio", str(r["id"])):
                    results.append({"type": "studio", **dict(r)})
            for r in conn.execute(
                "SELECT id, title, priority AS subtitle, subject_tag, source_url AS url FROM tasks WHERE lower(title) LIKE ? OR lower(subject_tag) LIKE ? LIMIT 8",
                (q, q),
            ).fetchall():
                results.append({"type": "task", **dict(r)})
        return results

    # ── Goals & Itemized Tasks ────────────────────────────────────────────────

    def list_goals(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            goal_rows = conn.execute(
                """SELECT * FROM goals
                   ORDER BY
                     CASE status WHEN 'active' THEN 0 WHEN 'completed' THEN 1 ELSE 2 END,
                     CASE WHEN target_iso = '' THEN 1 ELSE 0 END,
                     target_iso ASC,
                     id DESC"""
            ).fetchall()
            task_rows = conn.execute(
                "SELECT * FROM goal_tasks ORDER BY sort_order ASC, id ASC"
            ).fetchall()

        tasks_by_goal: dict[int, list[dict[str, Any]]] = {}
        for tr in task_rows:
            td = dict(tr)
            td["completed"] = bool(td["completed"])
            tasks_by_goal.setdefault(td["goal_id"], []).append(td)

        out: list[dict[str, Any]] = []
        for gr in goal_rows:
            gd = dict(gr)
            items = tasks_by_goal.get(gd["id"], [])
            gd["tasks"] = items
            gd["total_tasks"] = len(items)
            gd["completed_tasks"] = sum(1 for t in items if t["completed"])
            out.append(gd)
        return out

    def create_goal(
        self,
        title: str,
        subject_tag: str = "General",
        target_iso: str = "",
        source_type: str = "manual",
        source_id: str = "",
        tasks: list[str] | None = None,
    ) -> dict[str, Any]:
        now = now_manila_iso()
        with self.connect() as conn:
            cur = conn.execute(
                """INSERT INTO goals (title, subject_tag, source_type, source_id, target_iso, status, created_at)
                   VALUES (?, ?, ?, ?, ?, 'active', ?)""",
                (title.strip(), subject_tag or "General", source_type, source_id, target_iso or "", now),
            )
            goal_id = int(cur.lastrowid)
            for idx, task_title in enumerate(tasks or []):
                cleaned = task_title.strip()
                if cleaned:
                    conn.execute(
                        """INSERT INTO goal_tasks (goal_id, title, completed, sort_order, created_at)
                           VALUES (?, ?, 0, ?, ?)""",
                        (goal_id, cleaned, idx, now),
                    )
        return next(g for g in self.list_goals() if g["id"] == goal_id)

    def update_goal(
        self,
        goal_id: int,
        *,
        title: str | None = None,
        subject_tag: str | None = None,
        target_iso: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any] | None:
        fields: list[str] = []
        params: list[Any] = []
        if title is not None:
            fields.append("title = ?")
            params.append(title.strip())
        if subject_tag is not None:
            fields.append("subject_tag = ?")
            params.append(subject_tag)
        if target_iso is not None:
            fields.append("target_iso = ?")
            params.append(target_iso)
        if status is not None and status in {"active", "completed", "archived"}:
            fields.append("status = ?")
            params.append(status)
            fields.append("completed_at = ?")
            params.append(now_manila_iso() if status == "completed" else None)
        if not fields:
            return next((g for g in self.list_goals() if g["id"] == goal_id), None)

        params.append(goal_id)
        with self.connect() as conn:
            conn.execute(f"UPDATE goals SET {', '.join(fields)} WHERE id = ?", params)
        return next((g for g in self.list_goals() if g["id"] == goal_id), None)

    def delete_goal(self, goal_id: int) -> None:
        now = now_manila_iso()
        with self.connect() as conn:
            row = conn.execute(
                "SELECT source_type, source_id FROM goals WHERE id = ?",
                (goal_id,),
            ).fetchone()
            if row and row["source_type"] != "manual" and row["source_id"]:
                conn.execute(
                    """INSERT OR REPLACE INTO dismissed_goals (source_type, source_id, dismissed_at)
                       VALUES (?, ?, ?)""",
                    (str(row["source_type"]), str(row["source_id"]), now),
                )
            conn.execute("DELETE FROM goals WHERE id = ?", (goal_id,))

    def get_dismissed_goal_sources(self) -> set[tuple[str, str]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT source_type, source_id FROM dismissed_goals").fetchall()
        return {(str(r["source_type"]), str(r["source_id"])) for r in rows}

    def add_goal_task(self, goal_id: int, title: str) -> dict[str, Any] | None:
        cleaned = title.strip()
        if not cleaned:
            return None
        now = now_manila_iso()
        with self.connect() as conn:
            row = conn.execute("SELECT id FROM goals WHERE id = ?", (goal_id,)).fetchone()
            if not row:
                return None
            max_order = conn.execute(
                "SELECT COALESCE(MAX(sort_order), -1) FROM goal_tasks WHERE goal_id = ?",
                (goal_id,),
            ).fetchone()[0]
            cur = conn.execute(
                """INSERT INTO goal_tasks (goal_id, title, completed, sort_order, created_at)
                   VALUES (?, ?, 0, ?, ?)""",
                (goal_id, cleaned, int(max_order) + 1, now),
            )
            task_id = int(cur.lastrowid)
            created = conn.execute("SELECT * FROM goal_tasks WHERE id = ?", (task_id,)).fetchone()
        res = dict(created)
        res["completed"] = bool(res["completed"])
        return res

    def update_goal_task(
        self,
        goal_id: int,
        task_id: int,
        *,
        completed: bool | None = None,
        title: str | None = None,
    ) -> dict[str, Any] | None:
        fields: list[str] = []
        params: list[Any] = []
        if completed is not None:
            fields.append("completed = ?")
            params.append(1 if completed else 0)
            fields.append("completed_at = ?")
            params.append(now_manila_iso() if completed else None)
        if title is not None:
            fields.append("title = ?")
            params.append(title.strip())
        if not fields:
            return None
        params.extend([task_id, goal_id])
        with self.connect() as conn:
            conn.execute(
                f"UPDATE goal_tasks SET {', '.join(fields)} WHERE id = ? AND goal_id = ?",
                params,
            )
            row = conn.execute(
                "SELECT * FROM goal_tasks WHERE id = ? AND goal_id = ?",
                (task_id, goal_id),
            ).fetchone()
        if not row:
            return None
        res = dict(row)
        res["completed"] = bool(res["completed"])
        return res

    def delete_goal_task(self, goal_id: int, task_id: int) -> None:
        with self.connect() as conn:
            conn.execute(
                "DELETE FROM goal_tasks WHERE id = ? AND goal_id = ?",
                (task_id, goal_id),
            )

    def upsert_derived_goal(
        self,
        *,
        source_type: str,
        source_id: str,
        title: str,
        subject_tag: str,
        target_iso: str,
        itemized_tasks: list[str],
    ) -> int:
        """Idempotently create or update an auto-derived goal without overwriting user task state."""
        now = now_manila_iso()
        with self.connect() as conn:
            dismissed = conn.execute(
                "SELECT 1 FROM dismissed_goals WHERE source_type = ? AND source_id = ?",
                (source_type, source_id),
            ).fetchone()
            if dismissed:
                return 0
            existing = conn.execute(
                "SELECT id FROM goals WHERE source_type = ? AND source_id = ?",
                (source_type, source_id),
            ).fetchone()
            if existing:
                goal_id = int(existing["id"])
                conn.execute(
                    "UPDATE goals SET title = ?, subject_tag = ?, target_iso = ? WHERE id = ?",
                    (title.strip(), subject_tag or "General", target_iso or "", goal_id),
                )
                existing_titles = {
                    r["title"].strip().lower()
                    for r in conn.execute(
                        "SELECT title FROM goal_tasks WHERE goal_id = ?", (goal_id,)
                    ).fetchall()
                }
                max_order = conn.execute(
                    "SELECT COALESCE(MAX(sort_order), -1) FROM goal_tasks WHERE goal_id = ?",
                    (goal_id,),
                ).fetchone()[0]
                next_order = int(max_order) + 1
                for t in itemized_tasks:
                    cleaned = t.strip()
                    if cleaned and cleaned.lower() not in existing_titles:
                        conn.execute(
                            """INSERT INTO goal_tasks (goal_id, title, completed, sort_order, created_at)
                               VALUES (?, ?, 0, ?, ?)""",
                            (goal_id, cleaned, next_order, now),
                        )
                        next_order += 1
                return goal_id

            cur = conn.execute(
                """INSERT INTO goals (title, subject_tag, source_type, source_id, target_iso, status, created_at)
                   VALUES (?, ?, ?, ?, ?, 'active', ?)""",
                (title.strip(), subject_tag or "General", source_type, source_id, target_iso or "", now),
            )
            goal_id = int(cur.lastrowid)
            for idx, t in enumerate(itemized_tasks):
                cleaned = t.strip()
                if cleaned:
                    conn.execute(
                        """INSERT INTO goal_tasks (goal_id, title, completed, sort_order, created_at)
                           VALUES (?, ?, 0, ?, ?)""",
                        (goal_id, cleaned, idx, now),
                    )
            return goal_id
