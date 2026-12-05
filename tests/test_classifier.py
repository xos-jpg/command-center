"""Unit tests for YL3 subject matching, Gmail/Calendar/Drive classification."""

from __future__ import annotations

import pathlib
import sys

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from collector.classifier import (
    classify_calendar_event,
    classify_drive_file,
    classify_email,
    match_subject,
)
from collector.config_loader import StudioConfig, SubjectConfig, load_studio_config


def _test_config() -> StudioConfig:
    try:
        cfg = load_studio_config()
        if len(cfg.subjects) >= 8:
            return cfg
    except Exception:
        pass
    return StudioConfig(
        studio_root=PROJECT_ROOT,
        personal_account="tan.vincentchristian@gmail.com",
        lcup_account="vincentchristian.tan@email.lcup.edu.ph",
        timezone="Asia/Manila",
        vt_root_folder_id="root123",
        professor_allowlist={"prof.test@email.lcup.edu.ph"},
        subjects=[
            SubjectConfig(name="Pediatrics II", theme={}, keywords=["pediatrics", "neonate"], calendar_prefixes=["PED", "PED II"]),
            SubjectConfig(name="Medicine II", theme={}, keywords=["internal medicine", "heart failure"], calendar_prefixes=["MED", "IM"]),
            SubjectConfig(name="Surgery II", theme={}, keywords=["surgery", "appendicitis"], calendar_prefixes=["SURG"]),
            SubjectConfig(name="OB-GYN", theme={}, keywords=["obstetrics", "preeclampsia"], calendar_prefixes=["OB", "OBGYN"]),
            SubjectConfig(name="Psychiatry II", theme={}, keywords=["psychiatry", "bipolar"], calendar_prefixes=["PSYCH"]),
            SubjectConfig(name="Ophthalmology", theme={}, keywords=["ophthalmology", "glaucoma"], calendar_prefixes=["OPH", "OPHTHA"]),
            SubjectConfig(name="ENT", theme={}, keywords=["otorhinolaryngology", "otitis"], calendar_prefixes=["ENT"]),
            SubjectConfig(name="Forensic Medicine", theme={}, keywords=["forensic", "thanatology"], calendar_prefixes=["FORMED"]),
            SubjectConfig(name="Clinical Pathology", theme={}, keywords=["clinical pathology", "urinalysis"], calendar_prefixes=["CLINPATH"]),
            SubjectConfig(name="ResMed", theme={}, keywords=["resmed", "biostatistics"], calendar_prefixes=["RESMED", "COM MED"]),
        ],
        watched_drive_folders=[],
    )


def test_match_all_10_subjects() -> None:
    cfg = _test_config()
    cases = [
        ("PED II: Neonatal Sepsis SGD", "Pediatrics II"),
        ("IM Ward Conference: Heart Failure", "Medicine II"),
        ("SURG Acute Appendicitis Lecture", "Surgery II"),
        ("OB-GYN Preeclampsia Case", "OB-GYN"),
        ("PSYCH Bipolar Disorder Seminar", "Psychiatry II"),
        ("OPHTHA Acute Angle Closure Glaucoma", "Ophthalmology"),
        ("ENT Otitis Media Guidelines", "ENT"),
        ("FORMED Thanatology & Autopsy", "Forensic Medicine"),
        ("CLINPATH Urinalysis & CBC", "Clinical Pathology"),
        ("RESMED Biostatistics Cohort Study", "ResMed"),
    ]
    for text, expected in cases:
        assert match_subject(text, cfg.subjects) == expected


def test_classify_classroom_email_with_due_hint() -> None:
    cfg = _test_config()
    msg = {
        "id": "m1",
        "threadId": "t1",
        "labelIds": ["INBOX", "UNREAD"],
        "snippet": "Fundamentals of Ophthalmology Due tomorrow What&#39;s up for next week",
        "internalDate": "1795683585000",
        "payload": {
            "headers": [
                {"name": "From", "value": "Google Classroom <no-reply@classroom.google.com>"},
                {"name": "Subject", "value": 'New assignment: "Infomercial project"'},
            ]
        },
    }
    res = classify_email(msg, cfg.lcup_account, "lcup", cfg, "2026-11-26T17:00:00+08:00")
    assert res is not None
    assert res["category"] == "Classroom"
    assert res["subject_tag"] == "Ophthalmology"
    assert res["due_hint"].lower() == "due tomorrow"
    assert "What's up" in res["snippet"]
    assert res["priority"] == "high"
    assert res["is_unread"] == 1


def test_filter_promotional_noise_and_boost_professor() -> None:
    cfg = _test_config()
    promo = {
        "id": "m_promo",
        "threadId": "t_p",
        "labelIds": ["INBOX", "CATEGORY_PROMOTIONS"],
        "snippet": "50% off black friday",
        "payload": {
            "headers": [
                {"name": "From", "value": "Deals <deals@shop.example.com>"},
                {"name": "Subject", "value": "Flash Sale"},
                {"name": "List-Unsubscribe", "value": "<mailto:unsub@shop.example.com>"},
            ]
        },
    }
    assert classify_email(promo, cfg.personal_account, "personal", cfg, "2026-11-26T17:00:00+08:00") is None

    prof_email = next(iter(cfg.professor_allowlist))
    prof_msg = {
        "id": "m_prof",
        "threadId": "t_prof",
        "labelIds": ["INBOX", "UNREAD"],
        "snippet": "Please review the attached Surgery II LE3 TOS coverage",
        "payload": {
            "headers": [
                {"name": "From", "value": f"Dr. Faculty <{prof_email}>"},
                {"name": "Subject", "value": "Surgery II LE3 Coverage"},
            ]
        },
    }
    res = classify_email(prof_msg, cfg.lcup_account, "lcup", cfg, "2026-11-26T17:00:00+08:00")
    assert res is not None
    assert res["category"] == "Urgent"
    assert res["priority"] == "high"
    assert res["subject_tag"] == "Surgery II"


def test_classify_calendar_events() -> None:
    cfg = _test_config()
    exam = classify_calendar_event(
        {
            "id": "e1",
            "summary": "Obstetrics and Gynecology 3rd Long Exam",
            "start": {"dateTime": "2026-11-26T08:00:00+08:00"},
            "end": {"dateTime": "2026-11-26T10:00:00+08:00"},
            "location": "Rm 402",
        },
        "tan.vincentchristian@gmail.com",
        "YL3 1st Semester",
        cfg,
        "2026-11-26T17:00:00+08:00",
    )
    assert exam["event_type"] == "exam"
    assert exam["subject_tag"] == "OB-GYN"

    hol = classify_calendar_event(
        {
            "id": "e2",
            "summary": "Bonifacio Day",
            "start": {"date": "2026-11-30"},
            "end": {"date": "2026-12-01"},
        },
        "en.philippines#holiday@group.v.calendar.google.com",
        "Holidays in Philippines",
        cfg,
        "2026-11-26T17:00:00+08:00",
    )
    assert hol["event_type"] == "holiday"
    assert hol["is_all_day"] == 1


def test_classify_drive_file() -> None:
    cfg = _test_config()
    res = classify_drive_file(
        {
            "id": "df1",
            "name": "PED2_Immunization_PreRead_Trans.pdf",
            "mimeType": "application/pdf",
            "modifiedTime": "2026-11-26T08:00:00Z",
        },
        cfg.lcup_account,
        "lcup",
        "Pediatrics II Transes",
        "Pediatrics II",
        cfg,
        "2026-11-26T17:00:00+08:00",
    )
    assert res["file_kind"] == "Trans"
    assert res["subject_tag"] == "Pediatrics II"
    assert "drive.google.com/file/d/df1/view" in res["web_url"]


def test_ent_substring_does_not_leak_into_unrelated_items() -> None:
    cfg = _test_config()
    # Words containing "ent" (payment, parent, consent, Vincent, recent, event) must NOT match ENT
    for subj, snip, acct_lbl, expected_tag, expected_cat in [
        ("LCUP PAYMENT CONFIRMATION", "Student payment receipt", "lcup", "General", "Urgent"),
        ("Welcome to Adobe", "You recently created an Adobe ID for Vincent", "personal", "Personal", "Personal"),
        ("Security alert", "New sign-in on Windows for Vincent", "personal", "Personal", "Personal"),
        ("Thanks for filling out this form: PARENT CONSENT FORM", "INTEGRITAS event consent", "lcup", "General", "Med School"),
    ]:
        acct = cfg.lcup_account if acct_lbl == "lcup" else cfg.personal_account
        res = classify_email(
            {
                "id": "m_x",
                "threadId": "t_x",
                "labelIds": ["INBOX"],
                "snippet": snip,
                "payload": {"headers": [{"name": "From", "value": "Sender <no-reply@example.com>"}, {"name": "Subject", "value": subj}]},
            },
            acct,
            acct_lbl,
            cfg,
            "2026-11-26T21:00:00+08:00",
        )
        assert res is not None
        assert res["subject_tag"] == expected_tag
        assert res["category"] == expected_cat

    # Standalone ENT still matches ENT
    assert match_subject("ENT 3rd Long Exam Coverage", cfg.subjects) == "ENT"
    # Concatenated long terms like Google Classroom "Fundamentals ofOphthalmology" still match
    assert match_subject("Fundamentals ofOphthalmology 2026-2027", cfg.subjects) == "Ophthalmology"
    # Underscored filenames match Medicine II
    assert match_subject("Medicine_II_Heart_Failure_PreRead_Trans.pdf", cfg.subjects) == "Medicine II"
    # Drive "Recent (PERSONAL)" label must not trigger ENT
    drv = classify_drive_file(
        {"id": "d_pers", "name": "Grade calculator", "mimeType": "application/vnd.google-apps.spreadsheet", "modifiedTime": "2026-11-26T10:00:00Z"},
        cfg.personal_account,
        "personal",
        "Recent (PERSONAL)",
        "General",
        cfg,
        "2026-11-26T21:00:00+08:00",
    )
    assert drv["subject_tag"] == "Personal"


def test_longest_calendar_prefix_wins() -> None:
    cfg = _test_config()
    ev = classify_calendar_event(
        {
            "id": "e_com",
            "summary": "COM MED: Record & Assemble Health-Teaching Video",
            "start": {"dateTime": "2026-11-28T13:00:00+08:00"},
            "end": {"dateTime": "2026-11-28T15:00:00+08:00"},
        },
        "tan.vincentchristian@gmail.com",
        "YL3 1st Semester",
        cfg,
        "2026-11-26T21:00:00+08:00",
    )
    assert ev["subject_tag"] == "ResMed"
