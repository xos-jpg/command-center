"""Tests for Goals & Itemized Tasks feature (DB, deterministic deriver, FastAPI)."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from collector.goal_deriver import derive_goals_from_db
from server.app import create_app
from server.db import Database

MANILA_TZ = ZoneInfo("Asia/Manila")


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
    ref_now = datetime(2026, 12, 1, 9, 0, tzinfo=MANILA_TZ)
    recent_ts = int(datetime(2026, 11, 29, 10, 0, tzinfo=MANILA_TZ).timestamp())
    db.create_deadline(
        title="Surgery LE2",
        subject_tag="Surgery",
        target_iso="2026-12-10",
        kind="exam",
    )
    with db.connect() as conn:
        conn.execute(
            """INSERT INTO emails (id, account, account_label, thread_id, subject, sender_name, sender_email, snippet,
               received_at, received_ts, is_unread, category, subject_tag, priority, priority_score, gmail_url, raw_synced_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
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
                recent_ts,
                1,
                "classroom",
                "Pediatrics",
                "high",
                85,
                "https://mail.google.com/mail/u/0/#inbox/em-1",
                "2026-11-29T10:05:00+08:00",
            ),
        )

    counts = derive_goals_from_db(db, now=ref_now)
    assert counts["deadline"] == 1
    assert counts["email"] == 1

    goals = db.list_goals()
    assert len(goals) == 2
    surg_goal = next(g for g in goals if g["source_type"] == "deadline")
    assert surg_goal["total_tasks"] == 5
    assert any("Repetition Ledger" in t["title"] for t in surg_goal["tasks"])
    assert any("Distractor Autopsy" in t["title"] for t in surg_goal["tasks"])

    # Mark first task done and re-derive; completion state must be preserved
    first_task = surg_goal["tasks"][0]
    db.update_goal_task(surg_goal["id"], first_task["id"], completed=True)

    derive_goals_from_db(db, now=ref_now)
    goals_after = db.list_goals()
    surg_after = next(g for g in goals_after if g["source_type"] == "deadline")
    assert surg_after["completed_tasks"] == 1
    assert surg_after["total_tasks"] == 5


def test_derivation_skips_past_stale_read_noise_and_deleted_goals(tmp_path: Path) -> None:
    db = Database(tmp_path / "cc.db")
    ref_now = datetime(2026, 12, 24, 2, 0, tzinfo=MANILA_TZ)

    # Past deadline vs upcoming deadline
    db.create_deadline(title="Past LE1", subject_tag="IM", target_iso="2026-12-10", kind="exam")
    db.create_deadline(title="Upcoming LE4", subject_tag="OB-GYN", target_iso="2026-12-30", kind="exam")

    # Past calendar event vs upcoming calendar event
    past_ev_ts = int(datetime(2026, 12, 18, 9, 0, tzinfo=MANILA_TZ).timestamp())
    future_ev_ts = int(datetime(2026, 12, 28, 9, 0, tzinfo=MANILA_TZ).timestamp())
    db.replace_calendar_events(
        [
            {
                "id": "cal::past-exam",
                "calendar_id": "cal",
                "calendar_name": "YL3",
                "title": "Past Quiz",
                "description": "",
                "location": "",
                "start_iso": "2026-12-18T09:00:00+08:00",
                "end_iso": "2026-12-18T10:00:00+08:00",
                "start_ts": past_ev_ts,
                "is_all_day": 0,
                "event_type": "exam",
                "subject_tag": "OB-GYN",
                "html_link": "",
                "raw_synced_at": ref_now.isoformat(),
            },
            {
                "id": "cal::future-sgd",
                "calendar_id": "cal",
                "calendar_name": "YL3",
                "title": "OB-GYN SGD Case 7",
                "description": "",
                "location": "",
                "start_iso": "2026-12-28T09:00:00+08:00",
                "end_iso": "2026-12-28T11:00:00+08:00",
                "start_ts": future_ev_ts,
                "is_all_day": 0,
                "event_type": "class",
                "subject_tag": "OB-GYN",
                "html_link": "",
                "raw_synced_at": ref_now.isoformat(),
            },
        ]
    )

    old_ts = int(datetime(2026, 12, 11, 10, 0, tzinfo=MANILA_TZ).timestamp())
    past_due_ts = int(datetime(2026, 12, 20, 10, 0, tzinfo=MANILA_TZ).timestamp())
    fresh_ts = int(datetime(2026, 12, 24, 1, 17, tzinfo=MANILA_TZ).timestamp())

    db.replace_emails(
        [
            # 1. Stale 13-day-old classroom email -> skip
            {
                "id": "em-stale",
                "account": "lcup@example.com",
                "account_label": "lcup",
                "thread_id": "t1",
                "sender_name": "Google Classroom",
                "sender_email": "no-reply@classroom.google.com",
                "subject": 'New announcement: "Review OB Manual"',
                "snippet": "Review before class",
                "received_at": "2026-12-11T10:00:00+08:00",
                "received_ts": old_ts,
                "is_unread": 1,
                "category": "Classroom",
                "subject_tag": "OB-GYN",
                "priority": "high",
                "priority_score": 71,
                "due_hint": "",
                "gmail_url": "https://mail.google.com/1",
                "labels_json": '["UNREAD"]',
                "raw_synced_at": ref_now.isoformat(),
            },
            # 2. Recent email whose Due tomorrow has already passed (Dec 20 + 1 = Dec 21 < Dec 24) -> skip
            {
                "id": "em-past-due",
                "account": "lcup@example.com",
                "account_label": "lcup",
                "thread_id": "t2",
                "sender_name": "Google Classroom",
                "sender_email": "no-reply@classroom.google.com",
                "subject": 'Due tomorrow: "Old Lab Worksheet"',
                "snippet": "Due tomorrow",
                "received_at": "2026-12-20T10:00:00+08:00",
                "received_ts": past_due_ts,
                "is_unread": 1,
                "category": "Classroom",
                "subject_tag": "ResMed",
                "priority": "high",
                "priority_score": 86,
                "due_hint": "Due tomorrow",
                "gmail_url": "https://mail.google.com/2",
                "labels_json": '["UNREAD"]',
                "raw_synced_at": ref_now.isoformat(),
            },
            # 3. Recent already-read email -> skip
            {
                "id": "em-read",
                "account": "lcup@example.com",
                "account_label": "lcup",
                "thread_id": "t3",
                "sender_name": "Prof",
                "sender_email": "prof@email.lcup.edu.ph",
                "subject": "Re: Exam Coverage",
                "snippet": "Thanks",
                "received_at": "2026-12-24T01:17:00+08:00",
                "received_ts": fresh_ts,
                "is_unread": 0,
                "category": "Urgent",
                "subject_tag": "OB-GYN",
                "priority": "high",
                "priority_score": 70,
                "due_hint": "",
                "gmail_url": "https://mail.google.com/3",
                "labels_json": "[]",
                "raw_synced_at": ref_now.isoformat(),
            },
            # 4. Recent non-actionable Google Play notice -> skip
            {
                "id": "em-gplay",
                "account": "lcup@example.com",
                "account_label": "lcup",
                "thread_id": "t4",
                "sender_name": "Google Play",
                "sender_email": "googleplay-noreply@google.com",
                "subject": "Upcoming changes to Google Play purchase verification",
                "snippet": "Notice",
                "received_at": "2026-12-24T01:17:00+08:00",
                "received_ts": fresh_ts,
                "is_unread": 1,
                "category": "Urgent",
                "subject_tag": "General",
                "priority": "high",
                "priority_score": 75,
                "due_hint": "",
                "gmail_url": "https://mail.google.com/4",
                "labels_json": '["UNREAD"]',
                "raw_synced_at": ref_now.isoformat(),
            },
            # 5. Fresh unread actionable email -> KEEP
            {
                "id": "em-fresh",
                "account": "personal@example.com",
                "account_label": "personal",
                "thread_id": "t5",
                "sender_name": "Vince",
                "sender_email": "tan.vincentchristian@gmail.com",
                "subject": "Updated OB-GYN Study Schedule & Evening Light Reading Topics",
                "snippet": "Schedule for this week",
                "received_at": "2026-12-24T01:17:00+08:00",
                "received_ts": fresh_ts,
                "is_unread": 1,
                "category": "Urgent",
                "subject_tag": "OB-GYN",
                "priority": "high",
                "priority_score": 75,
                "due_hint": "Due Dec 29",
                "gmail_url": "https://mail.google.com/5",
                "labels_json": '["UNREAD"]',
                "raw_synced_at": ref_now.isoformat(),
            },
        ]
    )

    counts = derive_goals_from_db(db, now=ref_now)
    assert counts == {"deadline": 1, "exam": 1, "email": 1}

    goals = db.list_goals()
    titles = {g["title"] for g in goals}
    assert titles == {
        "Prepare: Upcoming LE4",
        "Prepare: OB-GYN SGD Case 7",
        "Updated OB-GYN Study Schedule & Evening Light Reading Topics",
    }
    email_goal = next(g for g in goals if g["source_type"] == "email")
    assert email_goal["target_iso"] == "2026-12-29"

    # Deleting a derived goal must dismiss it permanently so re-deriving does NOT resurrect it
    db.delete_goal(email_goal["id"])
    counts_after = derive_goals_from_db(db, now=ref_now)
    assert counts_after["email"] == 0
    assert all(g["source_id"] != "em:em-fresh" for g in db.list_goals())


def test_replace_emails_for_account_preserves_other_account(tmp_path: Path) -> None:
    db = Database(tmp_path / "cc.db")
    base = {
        "thread_id": "th",
        "sender_name": "Sender",
        "sender_email": "s@example.com",
        "subject": "Subj",
        "snippet": "Snip",
        "received_at": "2026-12-24T01:00:00+08:00",
        "received_ts": 1798045200,
        "is_unread": 1,
        "category": "Med School",
        "subject_tag": "General",
        "priority": "medium",
        "priority_score": 50,
        "due_hint": "",
        "gmail_url": "https://mail.google.com/x",
        "labels_json": "[]",
        "raw_synced_at": "2026-12-24T01:00:00+08:00",
    }
    db.replace_emails_for_account("lcup@example.com", [{**base, "id": "l1", "account": "lcup@example.com", "account_label": "lcup"}])
    db.replace_emails_for_account("pers@example.com", [{**base, "id": "p1", "account": "pers@example.com", "account_label": "personal"}])
    db.replace_emails_for_account("lcup@example.com", [{**base, "id": "l2", "account": "lcup@example.com", "account_label": "lcup"}])
    ids = {e["id"] for e in db.get_all_items()["emails"]}
    assert ids == {"l2", "p1"}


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


def test_goal_playbooks_api_and_expansion(tmp_path: Path) -> None:
    db = Database(tmp_path / "cc.db")
    app = create_app(db=db)
    client = TestClient(app)

    pb_res = client.get("/api/goals/playbooks")
    assert pb_res.status_code == 200
    pb_ids = {p["id"] for p in pb_res.json()}
    assert {"exam_70_30", "night_before", "lecture_trans", "sgd_case", "none"}.issubset(pb_ids)

    res_exam = client.post(
        "/api/goals",
        json={"title": "ResMed Finals", "subject_tag": "ResMed", "playbook": "exam_70_30"},
    )
    assert res_exam.status_code == 200
    exam_goal = res_exam.json()
    assert exam_goal["total_tasks"] == 5
    assert any("70%" in t["title"] for t in exam_goal["tasks"])
    assert any("Rapid Review" in t["title"] for t in exam_goal["tasks"])

    res_blitz = client.post(
        "/api/goals",
        json={"title": "ResMed Finals Blitz", "subject_tag": "ResMed", "playbook": "night_before"},
    )
    assert res_blitz.status_code == 200
    assert res_blitz.json()["total_tasks"] == 3

    res_blank = client.post(
        "/api/goals",
        json={"title": "Custom Admin Goal", "subject_tag": "General", "playbook": "none"},
    )
    assert res_blank.status_code == 200
    assert res_blank.json()["total_tasks"] == 0
