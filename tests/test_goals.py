"""Tests for Goals & Itemized Tasks feature (DB, deterministic deriver, FastAPI)."""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from collector.goal_deriver import derive_goals_from_db
from server.app import create_app
from server.db import Database


def test_manual_goal_and_itemized_tasks_crud(tmp_path: Path) -> None:
    db = Database(tmp_path / "cc.db")
    goal = db.create_goal(
        title="Master Cardiology LE2",
        subject_tag="IM",
        target_iso="2026-12-05",
        tasks=["Read Harrison CHF", "Do 30 QBank items"],
    )
    assert goal["title"] == "Master Cardiology LE2"
    assert goal["total_tasks"] == 2
    assert goal["completed_tasks"] == 0

    t1 = goal["tasks"][0]
    updated_t1 = db.update_goal_task(goal["id"], t1["id"], completed=True)
    assert updated_t1 is not None
    assert updated_t1["completed"] is True

    added = db.add_goal_task(goal["id"], "Review ECG strips")
    assert added is not None
    assert added["title"] == "Review ECG strips"

    goals = db.list_goals()
    assert len(goals) == 1
    assert goals[0]["total_tasks"] == 3
    assert goals[0]["completed_tasks"] == 1

    db.delete_goal_task(goal["id"], added["id"])
    assert db.list_goals()[0]["total_tasks"] == 2

    db.delete_goal(goal["id"])
    assert db.list_goals() == []


def test_deterministic_derivation_idempotent(tmp_path: Path) -> None:
    db = Database(tmp_path / "cc.db")
    db.create_deadline(
        title="Surgery LE2",
        subject_tag="Surgery",
        target_iso="2026-12-10",
        kind="exam",
    )
    with db.connect() as conn:
        conn.execute(
            """INSERT INTO emails (id, account, account_label, thread_id, subject, sender_name, sender_email, snippet,
               received_at, received_ts, category, subject_tag, priority, priority_score, gmail_url, raw_synced_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                "em-1",
                "lcup",
                "LCUP",
                "th-1",
                "Pediatrics SGD Case 4 Submission",
                "Prof. Santos",
                "santos@lcup.edu.ph",
                "Submit by Friday",
                "2026-11-29T10:00:00+08:00",
                1700000000,
                "classroom",
                "Pediatrics",
                "high",
                85,
                "https://mail.google.com/mail/u/0/#inbox/em-1",
                "2026-11-29T10:05:00+08:00",
            ),
        )

    counts = derive_goals_from_db(db)
    assert counts["deadline"] == 1
    assert counts["email"] == 1

    goals = db.list_goals()
    assert len(goals) == 2
    surg_goal = next(g for g in goals if g["source_type"] == "deadline")
    assert surg_goal["total_tasks"] == 3

    # Mark first task done and re-derive; completion state must be preserved
    first_task = surg_goal["tasks"][0]
    db.update_goal_task(surg_goal["id"], first_task["id"], completed=True)

    derive_goals_from_db(db)
    goals_after = db.list_goals()
    surg_after = next(g for g in goals_after if g["source_type"] == "deadline")
    assert surg_after["completed_tasks"] == 1
    assert surg_after["total_tasks"] == 3


def test_goals_api_endpoints(tmp_path: Path) -> None:
    db = Database(tmp_path / "cc.db")
    app = create_app(db=db)
    client = TestClient(app)

    res = client.post(
        "/api/goals",
        json={"title": "Finish OB-GYN Case", "subject_tag": "OB-GYN", "tasks": ["Read case"]},
    )
    assert res.status_code == 200
    goal = res.json()
    gid = goal["id"]

    res_list = client.get("/api/goals")
    assert res_list.status_code == 200
    assert len(res_list.json()) == 1

    res_boot = client.get("/api/bootstrap")
    assert res_boot.status_code == 200
    boot = res_boot.json()
    assert "goals" in boot
    assert len(boot["goals"]) == 1
    assert boot["goals"][0]["title"] == "Finish OB-GYN Case"
    assert boot["meta"]["counts"]["active_goals_count"] == 1

    res_derive = client.post("/api/goals/derive")
    assert res_derive.status_code == 200
    assert "derived" in res_derive.json()

    res_del = client.delete(f"/api/goals/{gid}")
    assert res_del.status_code == 200
    assert res_del.json()["deleted"] is True
