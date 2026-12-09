"""Unit tests for the self-contained static HTML snapshot exporter."""

from __future__ import annotations

import pathlib
import sys

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from collector.config_loader import StudioConfig, SubjectConfig
from exporter.static_export import export_snapshot
from server.db import Database


def test_export_snapshot_is_self_contained_and_escaped(tmp_path: pathlib.Path) -> None:
    db = Database(tmp_path / "snap.db")
    db.replace_emails(
        [
            {
                "id": "em_xss",
                "account": "tan.vincentchristian@gmail.com",
                "account_label": "personal",
                "thread_id": "t1",
                "sender_name": "Tester",
                "sender_email": "test@example.com",
                "subject": "Breakout </script><script>alert(1)</script>",
                "snippet": "Safe snippet",
                "received_at": "2026-11-26T12:00:00+08:00",
                "received_ts": 1795665600,
                "is_unread": 1,
                "category": "Personal",
                "subject_tag": "Personal",
                "priority": "low",
                "priority_score": 25,
                "due_hint": "",
                "gmail_url": "https://mail.google.com/",
                "labels_json": '["INBOX"]',
                "raw_synced_at": "2026-11-26T12:00:00+08:00",
            }
        ]
    )
    cfg = StudioConfig(
        studio_root=tmp_path,
        personal_account="tan.vincentchristian@gmail.com",
        lcup_account="vincentchristian.tan@email.lcup.edu.ph",
        timezone="Asia/Manila",
        vt_root_folder_id="vt",
        professor_allowlist=set(),
        subjects=[SubjectConfig(name="Medicine II", theme={"h1_bg": "#1B365D", "tint_border": "#1B365D"})],
        watched_drive_folders=[],
    )
    out = export_snapshot(
        db=db,
        config=cfg,
        output_path=tmp_path / "snapshot.html",
        web_dir=PROJECT_ROOT / "web",
        meta_path=tmp_path / "meta.json",
    )
    html = out.read_text(encoding="utf-8")
    assert "window.__STATIC_SNAPSHOT__ =" in html
    assert "</script><script>alert(1)</script>" not in html
    assert '<link rel="stylesheet" href="/static/styles.css"' not in html
    assert '<script src="/static/app.js"' not in html
    assert "<style>" in html
    assert "pomo-wheel-hours" in html
    assert "pomo-wheel-mins" in html
    assert "topbar-pomo-pill" in html
    assert "pomo-pip-btn" in html
    assert "appearance-picker-btn" in html
    assert "appearance-menu" in html
    assert "sound-menu" in html
    assert "view-library" in html
    assert "view-focus" in html
    assert "studio-filter-pills" in html
    assert "sound-timer-test-btn" in html
    assert "btn-sync-refresh" in html
    assert "palette-footer" in html
    assert "createDynamicsCompressor" in html
    assert "goals-pomo-min-input" in html
    assert "goals-pomo-dec" in html
    assert "goals-pomo-inc" in html
    assert "pomo-break-presets" in html
    assert "habit-strip" in html
    assert "workload-meter" in html
    assert "pomo-autocycle-btn" in html
    assert "pomo-flow-btn" in html
    assert "ambient-volume" in html
    assert "focus-subject-mix" in html
    assert "ritual-modal" in html
    assert "habit-inline-form" in html
    assert "slot-popover" in html
    assert "pomo-dock-compact" in html
    assert "const ctx = soundEngine.ctx;" in html
    assert "kpi-next-milestone-value" in html
    assert "data-countdown-target" in html
    assert "updateCountdowns" in html
    assert "quick-add-btn" in html
    assert "quick-add-menu" in html
    assert "formatMilestoneSub" in html
    assert "meta-theme-color" in html
    assert "app-favicon" in html
    assert "<title>Command Center</title>" in html
    assert "focus-heatmap" in html
    assert "desktop-titlebar" in html
    assert "win-btn-close" in html
    assert "overflow-wrap: anywhere" in html
    assert "win-resize-handles" in html
    assert "start_resize" in html
    assert "pip-mode-focus" in html
    assert "pip-mode-break" in html
    assert "buildPomoPipPayload" in html
    assert "__handlePipAction" in html
