"""Tests for Habits, Daily Rituals, Task Timeblocking, and Focus Insights."""

from __future__ import annotations

import pathlib
import sys

from fastapi.testclient import TestClient

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from collector.config_loader import StudioConfig, SubjectConfig
from server.app import create_app
from server.db import Database


def _cfg(tmp_path: pathlib.Path) -> StudioConfig:
    return StudioConfig(
        studio_root=tmp_path,
        personal_account="tan.vincentchristian@gmail.com",
        lcup_account="vincentchristian.tan@email.lcup.edu.ph",
        timezone="Asia/Manila",
        vt_root_folder_id="vt",
        professor_allowlist=set(),
        subjects=[SubjectConfig(name="Medicine II", theme={"h1_bg": "#1B365D", "tint_border": "#1B365D"})],
        watched_drive_folders=[],
    )


def test_habits_rituals_timeblocking_and_focus_insights(tmp_path: pathlib.Path) -> None:
    db = Database(tmp_path / "upgrades.db")
    app = create_app(db=db, config=_cfg(tmp_path))
    client = TestClient(app)

    # 1. Default seeded habits + create + toggle + delete
    habits = client.get("/api/habits").json()
    assert len(habits) == 4
    created_h = client.post("/api/habits", json={"name": "Flashcards", "icon": "⚡"}).json()
    assert created_h["name"] == "Flashcards"
    toggled = client.post(f"/api/habits/{created_h['id']}/toggle").json()
    assert toggled["completed_today"] is True
    assert toggled["streak_days"] == 1
    untoggled = client.post(f"/api/habits/{created_h['id']}/toggle").json()
    assert untoggled["completed_today"] is False
    assert untoggled["streak_days"] == 0
    assert client.delete(f"/api/habits/{created_h['id']}").status_code == 200

    # 2. Task timeblocking (est_minutes & scheduled_start)
    task = client.post(
        "/api/tasks",
        json={"title": "Review Cardiology", "est_minutes": 45, "scheduled_start": "14:00"},
    ).json()
    assert task["est_minutes"] == 45
    assert task["scheduled_start"] == "14:00"
    patched = client.patch(
        f"/api/tasks/{task['id']}",
        json={"est_minutes": 60, "scheduled_start": "15:30"},
    ).json()
    assert patched["est_minutes"] == 60
    assert patched["scheduled_start"] == "15:30"

    # 3. Daily rituals + history + carryover
    with db.connect() as conn:
        conn.execute(
            """
            INSERT INTO daily_rituals (day, kind, intention, study_target_min, win_note, completed_at)
            VALUES ('2025-01-01', 'evening', '', 120, 'Finished Cardio LE1; carry over OB-GYN', '2025-01-01T21:00:00+08:00')
            """
        )
    r_res = client.post(
        "/api/rituals",
        json={"kind": "morning", "intention": "Master Heart Failure", "study_target_min": 180},
    )
    assert r_res.status_code == 200
    r_json = r_res.json()
    assert r_json["morning"]["intention"] == "Master Heart Failure"
    assert r_json["yesterday_carryover"]["date"] == "2025-01-01"
    assert "OB-GYN" in r_json["yesterday_carryover"]["win_note"]
    assert len(r_json["history"]) >= 2

    hist_res = client.get("/api/rituals/history?days=7")
    assert hist_res.status_code == 200
    assert len(hist_res.json()["items"]) >= 2

    # 4. Focus subject_mix & peak_hour
    f_res = client.post("/api/focus", json={"duration_min": 50, "subject_tag": "Medicine II", "mode": "pomodoro"}).json()
    stats = f_res["stats"]
    assert stats["subject_mix"][0]["subject_tag"] == "Medicine II"
    assert stats["subject_mix"][0]["minutes"] == 50
    assert stats["peak_hour"] is not None
    assert len(stats["hourly_buckets"]) == 24

    # 5. Bootstrap includes habits and rituals
    boot = client.get("/api/bootstrap").json()
    assert len(boot["habits"]) == 4
    assert boot["rituals"]["morning"]["intention"] == "Master Heart Failure"


def test_concurrent_clock_ambient_wiring() -> None:
    html = (PROJECT_ROOT / "web" / "index.html").read_text(encoding="utf-8")
    js = (PROJECT_ROOT / "web" / "app.js").read_text(encoding="utf-8")
    css = (PROJECT_ROOT / "web" / "styles.css").read_text(encoding="utf-8")

    assert 'id="pomo-clock-btn"' in html
    assert 'id="clock-style-select"' in html
    assert 'id="pomo-chime-btn"' in html
    assert 'data-ambient="brown"' in html
    assert 'data-ambient="rain"' in html
    assert 'data-ambient="binaural"' in html
    assert '<select id="goal-subject-input"' in html
    assert "goal-subject-datalist" not in html
    for symbol in (
        "setClockAmbient",
        "startClockAmbient",
        "stopClockAmbient",
        "_buildClockBuffer",
        "clockGain",
        "setClockStyle",
        "cycleClockChime",
        "playClockIntervalChime",
    ):
        assert symbol in js
    assert ".pomo-clock-btn.active" in css
    assert ".pomo-chime-btn.active" in css
