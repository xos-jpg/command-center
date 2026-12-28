"""Load read-only LCUP Med Studio configuration for subjects, accounts, and watched folders."""

from __future__ import annotations

import json
import os
import pathlib
from dataclasses import dataclass, field
from typing import Any

DEFAULT_STUDIO_ROOT = pathlib.Path(
    os.environ.get(
        "LCUP_STUDIO_ROOT",
        pathlib.Path.home() / ".gemini" / "antigravity" / "scratch" / "lcup-med-studio",
    )
)


@dataclass
class SubjectConfig:
    name: str
    theme: dict[str, str]
    keywords: list[str] = field(default_factory=list)
    calendar_prefixes: list[str] = field(default_factory=list)
    yl3_trans_folder_id: str | None = None
    yl3_ppt_folder_id: str | None = None
    vt_folder_id: str | None = None


@dataclass
class StudioConfig:
    studio_root: pathlib.Path
    personal_account: str
    lcup_account: str
    timezone: str
    vt_root_folder_id: str
    professor_allowlist: set[str]
    subjects: list[SubjectConfig]
    watched_drive_folders: list[dict[str, str]]


def load_studio_config(studio_root: pathlib.Path | str = DEFAULT_STUDIO_ROOT) -> StudioConfig:
    root = pathlib.Path(studio_root)
    cfg_path = root / "config.json"
    raw: dict[str, Any] = {}
    if cfg_path.exists():
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))

    accounts = raw.get("accounts", {})
    personal = accounts.get("personal") or raw.get("personal_account") or "tan.vincentchristian@gmail.com"
    lcup = accounts.get("lcup") or raw.get("lcup_account") or "vincentchristian.tan@email.lcup.edu.ph"
    timezone = raw.get("timezone", "Asia/Manila")
    vt_root_folder_id = raw.get("vt_root_folder_id", "1QTu5BNmDwBbRKH4x9Cl-G-35OtMkZin0")
    allowlist = {e.lower() for e in raw.get("professor_drive_allowlist_emails", [])}

    subjects: list[SubjectConfig] = []
    for s in raw.get("subjects", []):
        if s.get("name") == "Uncategorized":
            continue
        subjects.append(
            SubjectConfig(
                name=s["name"],
                theme=s.get("theme", {"h1_bg": "#1E293B", "h2_text": "#334155", "tint_bg": "#F8FAFC", "tint_border": "#334155"}),
                keywords=s.get("keywords", []),
                calendar_prefixes=s.get("calendar_prefixes", []),
                yl3_trans_folder_id=s.get("yl3_trans_folder_id"),
                yl3_ppt_folder_id=s.get("yl3_ppt_folder_id"),
                vt_folder_id=s.get("vt_folder_id"),
            )
        )

    drive_sources = raw.get("drive_sources", {})
    personal_src = drive_sources.get("personal", {})
    lcup_src = drive_sources.get("lcup", {})

    watched: list[dict[str, str]] = []
    if personal_src.get("tos_folder_id"):
        watched.append({"account": personal, "account_label": "personal", "folder_id": personal_src["tos_folder_id"], "label": "TOS & Exam Specs", "subject": "General"})
    if raw.get("vt_med_yl3_folder_id"):
        watched.append({"account": personal, "account_label": "personal", "folder_id": raw["vt_med_yl3_folder_id"], "label": "VT Med YL3 Studio", "subject": "General"})
    if raw.get("vt_references_folder_id"):
        watched.append({"account": personal, "account_label": "personal", "folder_id": raw["vt_references_folder_id"], "label": "VT References", "subject": "General"})
    if lcup_src.get("yl3_schedule_folder_id"):
        watched.append({"account": lcup, "account_label": "lcup", "folder_id": lcup_src["yl3_schedule_folder_id"], "label": "YL3 Schedule", "subject": "General"})
    if lcup_src.get("yl3_trans_folder_id"):
        watched.append({"account": lcup, "account_label": "lcup", "folder_id": lcup_src["yl3_trans_folder_id"], "label": "YL3 Transes", "subject": "General"})
    if lcup_src.get("yl3_ppts_folder_id"):
        watched.append({"account": lcup, "account_label": "lcup", "folder_id": lcup_src["yl3_ppts_folder_id"], "label": "YL3 PPTs", "subject": "General"})

    for subj in subjects:
        if subj.yl3_trans_folder_id:
            watched.append({"account": lcup, "account_label": "lcup", "folder_id": subj.yl3_trans_folder_id, "label": f"{subj.name} Transes", "subject": subj.name})
        if subj.yl3_ppt_folder_id:
            watched.append({"account": lcup, "account_label": "lcup", "folder_id": subj.yl3_ppt_folder_id, "label": f"{subj.name} PPTs", "subject": subj.name})

    return StudioConfig(
        studio_root=root,
        personal_account=personal,
        lcup_account=lcup,
        timezone=timezone,
        vt_root_folder_id=vt_root_folder_id,
        professor_allowlist=allowlist,
        subjects=subjects,
        watched_drive_folders=watched,
    )
