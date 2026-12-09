"""Shared dashboard bootstrap payload builder used by FastAPI and static HTML export."""

from __future__ import annotations

import json
import pathlib
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from collector.config_loader import StudioConfig, load_studio_config
from server.db import Database

MANILA_TZ = ZoneInfo("Asia/Manila")
DEFAULT_SNAPSHOT_META = pathlib.Path(__file__).resolve().parent.parent / "exports" / "snapshot_meta.json"


def _load_snapshot_meta(meta_path: pathlib.Path = DEFAULT_SNAPSHOT_META) -> dict[str, Any]:
    if meta_path.exists():
        try:
            return json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def build_bootstrap_payload(
    db: Database,
    config: StudioConfig | None = None,
    snapshot_meta_path: pathlib.Path = DEFAULT_SNAPSHOT_META,
) -> dict[str, Any]:
    cfg = config or load_studio_config()
    raw = db.get_all_items()
    now = datetime.now(MANILA_TZ)
    today_str = now.date().isoformat()
    now_ts = int(now.timestamp())

    emails = raw["emails"]
    events = raw["events"]
    drive_files = raw["drive_files"]
    studio_artifacts = raw["studio_artifacts"]
    tasks = raw["tasks"]
    goals = raw.get("goals", [])
    habits = raw.get("habits", [])
    rituals = raw.get("rituals", {})
    custom_deadlines = raw["custom_deadlines"]
    focus = raw["focus"]
    last_sync = raw["last_sync"]

    # Active urgent / classroom / unread counts (excluding done, irrelevant, hidden, or snoozed)
    def _is_snoozed(item: dict[str, Any]) -> bool:
        sn = item.get("triage", {}).get("snoozed_until")
        return bool(sn and sn > now.isoformat())

    def _is_active(item: dict[str, Any]) -> bool:
        tr = item.get("triage", {})
        return not tr.get("done") and not tr.get("irrelevant") and not tr.get("hidden")

    active_emails = [e for e in emails if _is_active(e) and not _is_snoozed(e)]
    urgent_count = sum(1 for e in active_emails if e["category"] in ("Urgent", "Classroom") or e["priority"] == "high")
    unread_count = sum(1 for e in active_emails if e["is_unread"])
    today_events = [ev for ev in events if ev["start_iso"][:10] == today_str]
    active_drives = [df for df in drive_files if _is_active(df)]
    new_drive_count = sum(1 for df in active_drives if df.get("is_new"))

    # Compute countdown candidates (upcoming exams + custom deadlines)
    countdowns: list[dict[str, Any]] = []
    for ev in events:
        if ev["event_type"] == "exam" and ev["start_ts"] >= now_ts - 3600:
            countdowns.append(
                {
                    "id": f"ev:{ev['id']}",
                    "title": ev["title"],
                    "subject_tag": ev["subject_tag"],
                    "target_iso": ev["start_iso"],
                    "kind": "exam",
                    "location": ev.get("location", ""),
                    "url": ev.get("html_link", ""),
                    "source": "calendar",
                }
            )
    for cd in custom_deadlines:
        countdowns.append(
            {
                "id": f"cd:{cd['id']}",
                "raw_id": cd["id"],
                "title": cd["title"],
                "subject_tag": cd["subject_tag"],
                "target_iso": cd["target_iso"],
                "kind": cd["kind"],
                "location": cd.get("notes", ""),
                "url": "",
                "source": "custom",
            }
        )
    countdowns.sort(key=lambda c: c["target_iso"])
    next_exam = next((c for c in countdowns if c["target_iso"] >= now.isoformat()), countdowns[0] if countdowns else None)

    # Subject list with counts
    subject_cards: list[dict[str, Any]] = []
    for subj in cfg.subjects:
        s_name = subj.name
        subject_cards.append(
            {
                "name": s_name,
                "theme": subj.theme,
                "counts": {
                    "emails": sum(1 for e in active_emails if e["subject_tag"] == s_name),
                    "events": sum(1 for ev in events if ev["subject_tag"] == s_name and ev["start_ts"] >= now_ts - 86400),
                    "drive": sum(1 for df in active_drives if df["subject_tag"] == s_name),
                    "studio": sum(1 for st in studio_artifacts if st["subject_tag"] == s_name and not st["triage"].get("irrelevant") and not st["triage"].get("hidden")),
                },
            }
        )

    snap_meta = _load_snapshot_meta(snapshot_meta_path)

    return {
        "meta": {
            "generated_at": now.isoformat(),
            "timezone": cfg.timezone,
            "accounts": {
                "lcup": cfg.lcup_account,
                "personal": cfg.personal_account,
            },
            "last_sync": last_sync,
            "snapshot_drive_url": snap_meta.get("drive_url", ""),
            "counts": {
                "next_exam": next_exam,
                "today_events_count": len(today_events),
                "urgent_count": urgent_count,
                "unread_count": unread_count,
                "new_drive_count": new_drive_count,
                "open_tasks_count": sum(1 for t in tasks if not t["completed"]),
                "active_goals_count": sum(1 for g in goals if g.get("status") == "active"),
                "focus_minutes_today": focus["today_minutes"],
                "focus_streak_days": focus["streak_days"],
            },
        },
        "subjects": subject_cards,
        "emails": emails,
        "events": events,
        "drive_files": drive_files,
        "studio_artifacts": studio_artifacts,
        "tasks": tasks,
        "goals": goals,
        "habits": habits,
        "rituals": rituals,
        "custom_deadlines": custom_deadlines,
        "countdowns": countdowns,
        "focus": focus,
    }
