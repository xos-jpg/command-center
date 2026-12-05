"""Unit & API integration tests for SQLite persistence and FastAPI endpoints."""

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


def _sample_email(eid: str = "e1") -> dict:
    return {
        "id": eid,
        "account": "vincentchristian.tan@email.lcup.edu.ph",
        "account_label": "lcup",
        "thread_id": f"th_{eid}",
        "sender_name": "Dr. Villanueva",
        "sender_email": "biancakatrina.villanueva@email.lcup.edu.ph",
        "subject": "Medicine II Heart Failure SGD",
        "snippet": "Please read Chapter 252 before Tuesday",
        "received_at": "2026-11-26T09:00:00+08:00",
        "received_ts": 1795654800,
        "is_unread": 1,
        "category": "Urgent",
        "subject_tag": "Medicine II",
        "priority": "high",
        "priority_score": 88,
        "due_hint": "",
        "gmail_url": "https://mail.google.com/mail/u/?authuser=vincentchristian.tan@email.lcup.edu.ph#inbox/th_e1",
        "labels_json": '["INBOX","UNREAD"]',
        "raw_synced_at": "2026-11-26T10:00:00+08:00",
    }


def _make_client(tmp_path: pathlib.Path) -> tuple[TestClient, Database, pathlib.Path]:
    studio_root = tmp_path / "studio"
    work_dir = studio_root / "work"
    work_dir.mkdir(parents=True)
    outside_file = tmp_path / "secret.txt"
    outside_file.write_text("top-secret", encoding="utf-8")

    db = Database(tmp_path / "cc.db")
    cfg = StudioConfig(
        studio_root=studio_root,
        personal_account="tan.vincentchristian@gmail.com",
        lcup_account="vincentchristian.tan@email.lcup.edu.ph",
        timezone="Asia/Manila",
        vt_root_folder_id="vt_root",
        professor_allowlist=set(),
        subjects=[SubjectConfig(name="Medicine II", theme={"h1_bg": "#1B365D", "tint_border": "#1B365D"})],
        watched_drive_folders=[],
    )
    app = create_app(db=db, config=cfg)
    return TestClient(app), db, outside_file


def test_triage_persists_across_resync(tmp_path: pathlib.Path) -> None:
    client, db, _ = _make_client(tmp_path)
    db.replace_emails([_sample_email("e1")])

    r = client.post("/api/triage/email/e1", json={"pinned": True, "note": "Review Harrison ch252"})
    assert r.status_code == 200
    assert r.json()["pinned"] == 1

    # Simulate fresh sync replacing emails table
    db.replace_emails([_sample_email("e1")])

    boot = client.get("/api/bootstrap").json()
    assert len(boot["emails"]) == 1
    assert boot["emails"][0]["triage"]["pinned"] is True
    assert boot["emails"][0]["triage"]["note"] == "Review Harrison ch252"


def test_tasks_deadlines_focus_and_search(tmp_path: pathlib.Path) -> None:
    client, db, _ = _make_client(tmp_path)
    db.replace_emails([_sample_email("e1")])

    # Create, toggle, delete task
    t = client.post("/api/tasks", json={"title": "Finish HF trans", "subject_tag": "Medicine II", "priority": "high"}).json()
    assert t["title"] == "Finish HF trans"
    t2 = client.patch(f"/api/tasks/{t['id']}", json={"completed": True}).json()
    assert t2["completed"] == 1
    assert client.delete(f"/api/tasks/{t['id']}").status_code == 200

    # Custom deadline
    dl = client.post(
        "/api/deadlines",
        json={"title": "Medicine II LE3", "subject_tag": "Medicine II", "target_iso": "2026-12-02T08:00:00+08:00"},
    ).json()
    assert dl["title"] == "Medicine II LE3"
    assert client.delete(f"/api/deadlines/{dl['id']}").status_code == 200

    # Focus session logging
    f_res = client.post("/api/focus", json={"duration_min": 25, "subject_tag": "Medicine II", "mode": "pomodoro"}).json()
    assert f_res["stats"]["today_minutes"] == 25
    assert f_res["stats"]["streak_days"] >= 1
    assert "heatmap" in f_res["stats"]
    assert len(f_res["stats"]["heatmap"]) >= 106
    assert f_res["stats"]["heatmap"][-1]["minutes"] == 25
    assert f_res["stats"]["heatmap"][-1]["level"] == 1
    assert f_res["stats"]["heatmap_total_minutes"] == 25
    assert f_res["stats"]["heatmap_active_days"] == 1

    # Universal search
    hits = client.get("/api/search", params={"q": "Heart Failure"}).json()
    assert any(h["type"] == "email" and h["id"] == "e1" for h in hits)


def test_local_file_path_traversal_blocked(tmp_path: pathlib.Path) -> None:
    client, db, outside_file = _make_client(tmp_path)
    db.replace_studio_artifacts(
        [
            {
                "id": "bad_art",
                "kind": "Study Trans PDF",
                "title": "Escaped",
                "subject_tag": "General",
                "file_path": str(outside_file),
                "drive_url": "",
                "modified_time": "2026-11-26T10:00:00+08:00",
                "summary_text": "",
            }
        ]
    )
    resp = client.get("/api/local-file/bad_art")
    assert resp.status_code == 403


def test_irrelevant_and_bulk_delete_persists_across_resync(tmp_path: pathlib.Path) -> None:
    client, db, _ = _make_client(tmp_path)
    db.replace_emails([_sample_email("e1"), _sample_email("e2"), _sample_email("e3")])

    # Mark e1 irrelevant
    r = client.post("/api/triage/email/e1", json={"irrelevant": True})
    assert r.status_code == 200
    assert r.json()["irrelevant"] == 1

    # Bulk mark e2 irrelevant, then restore e2
    b1 = client.post("/api/bulk", json={"action": "irrelevant", "items": [{"item_type": "email", "item_id": "e2"}]}).json()
    assert b1["affected"] == 1
    boot1 = client.get("/api/bootstrap").json()
    assert boot1["meta"]["counts"]["urgent_count"] == 1  # only e3 active

    client.post("/api/bulk", json={"action": "restore", "items": [{"item_type": "email", "item_id": "e2"}]})
    boot2 = client.get("/api/bootstrap").json()
    assert boot2["meta"]["counts"]["urgent_count"] == 2  # e2 + e3 active

    # Bulk delete e1 + e2 (tombstones survive re-sync) and a task
    t = client.post("/api/tasks", json={"title": "Delete me", "subject_tag": "General"}).json()
    b2 = client.post(
        "/api/bulk",
        json={
            "action": "delete",
            "items": [
                {"item_type": "email", "item_id": "e1"},
                {"item_type": "email", "item_id": "e2"},
                {"item_type": "task", "item_id": str(t["id"])},
            ],
        },
    ).json()
    assert b2["affected"] == 3

    # Simulate fresh re-sync bringing e1 and e2 back from Gmail
    db.replace_emails([_sample_email("e1"), _sample_email("e2"), _sample_email("e3")])
    boot3 = client.get("/api/bootstrap").json()
    assert [em["id"] for em in boot3["emails"]] == ["e3"]
    assert boot3["tasks"] == []


def test_frontend_routes_set_no_cache_headers(tmp_path: pathlib.Path) -> None:
    client, _, _ = _make_client(tmp_path)
    for path in ("/", "/static/app.js", "/static/styles.css"):
        resp = client.get(path)
        assert resp.status_code == 200
        assert "no-cache" in resp.headers.get("cache-control", "").lower()
