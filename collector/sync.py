"""Sync orchestrator for Gmail, Calendar, Drive, local lcup-med-studio, and snapshot export."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import pathlib
import sys

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from collector.classifier import (
    CLASS_EVENT_PATTERNS,
    EXAM_EVENT_PATTERNS,
    URGENT_EMAIL_PATTERNS,
    classify_calendar_event,
    classify_drive_file,
    classify_email,
    match_subject,
)
from collector.config_loader import load_studio_config
from collector.studio_scanner import scan_studio_work
from collector.workspace_cli import (
    fetch_calendar_events,
    fetch_drive_radar,
    fetch_gmail_messages,
    upload_snapshot_to_drive,
)
from exporter.static_export import export_snapshot, save_snapshot_meta
from server.db import Database, now_manila_iso


def reclassify_stored_rows(db: Database, config) -> dict[str, int]:
    """Re-apply subject/category/priority rules to existing SQLite rows without hitting APIs."""
    import re as _re

    updated = {"emails": 0, "events": 0, "drive_files": 0}
    with db.connect() as conn:
        for row in conn.execute("SELECT * FROM emails").fetchall():
            r = dict(row)
            account_label = r["account_label"]
            subject = r["subject"]
            snippet = r["snippet"]
            sender_name = r["sender_name"]
            sender_email = r["sender_email"]
            labels = json.loads(r.get("labels_json") or "[]")
            is_unread = bool(r["is_unread"])
            due_hint = r["due_hint"]

            low_combined = f"{subject} {snippet} {sender_name} {sender_email}".lower()
            is_classroom = (
                "classroom.google.com" in sender_email
                or "chime-notifications" in sender_email
                or "google classroom" in low_combined
                or "new assignment" in low_combined
                or "new announcement" in low_combined
                or "new material" in low_combined
            )
            is_prof = sender_email in config.professor_allowlist
            has_urgent_kw = any(_re.search(pat, low_combined) for pat in URGENT_EMAIL_PATTERNS)

            subject_tag = match_subject(
                f"{subject} {snippet}",
                config.subjects,
                fallback_subject="General" if account_label == "lcup" else "Personal",
            )
            if is_classroom:
                category = "Classroom"
            elif is_prof or has_urgent_kw or ("IMPORTANT" in labels and is_unread and account_label == "lcup"):
                category = "Urgent"
            elif account_label == "lcup" or subject_tag not in ("General", "Personal"):
                category = "Med School"
            else:
                category = "Personal"

            score = 20
            if is_unread:
                score += 25
            if category == "Urgent":
                score += 30
            elif category == "Classroom":
                score += 26
            elif category == "Med School":
                score += 12
            if is_prof:
                score += 20
            if due_hint:
                score += 15
            if "STARRED" in labels:
                score += 10
            score = min(100, score)
            priority = "high" if score >= 65 else ("medium" if score >= 40 else "low")

            conn.execute(
                "UPDATE emails SET category = ?, subject_tag = ?, priority = ?, priority_score = ? WHERE id = ?",
                (category, subject_tag, priority, score, r["id"]),
            )
            updated["emails"] += 1

        for row in conn.execute("SELECT * FROM calendar_events").fetchall():
            r = dict(row)
            text = f"{r['title']} {r['description']}"
            low_text = text.lower()
            low_cal = r["calendar_name"].lower()
            subject_tag = match_subject(text, config.subjects, fallback_subject="General")
            if "holiday" in low_cal or "holiday" in r["calendar_id"].lower():
                event_type = "holiday"
                subject_tag = "General"
            elif any(_re.search(pat, low_text) for pat in EXAM_EVENT_PATTERNS):
                event_type = "exam"
            elif "family" in low_cal:
                event_type = "personal"
                if subject_tag == "General":
                    subject_tag = "Personal"
            elif subject_tag != "General" or any(_re.search(pat, low_text) for pat in CLASS_EVENT_PATTERNS) or "yl3" in low_cal:
                event_type = "class"
            else:
                event_type = "personal"
                subject_tag = "Personal"
            conn.execute(
                "UPDATE calendar_events SET event_type = ?, subject_tag = ? WHERE id = ?",
                (event_type, subject_tag, r["id"]),
            )
            updated["events"] += 1

        for row in conn.execute("SELECT * FROM drive_files").fetchall():
            r = dict(row)
            src = r["source_label"]
            match_src = "" if src.startswith("Recent (") else src
            fallback = "General" if r["account_label"] == "lcup" else "Personal"
            subject_tag = match_subject(f"{r['name']} {match_src}", config.subjects, fallback_subject=fallback)
            conn.execute(
                "UPDATE drive_files SET subject_tag = ? WHERE id = ?",
                (subject_tag, r["id"]),
            )
            updated["drive_files"] += 1

    return updated


def run_sync(
    full: bool = True,
    local_only: bool = False,
    reclassify_only: bool = False,
    do_export_html: bool = True,
    upload_drive: bool = False,
    db_path: pathlib.Path | None = None,
) -> dict:
    config = load_studio_config()
    db = Database(db_path) if db_path else Database()
    sync_id = db.start_sync_run()
    now_iso = now_manila_iso()
    errors: list[str] = []
    counts: dict = {
        "emails": 0,
        "events": 0,
        "drive_files": 0,
        "drive_new": 0,
        "studio_artifacts": 0,
        "snapshot_path": "",
        "snapshot_drive_url": "",
    }

    try:
        # Always scan local lcup-med-studio
        studio_rows = scan_studio_work(config)
        counts["studio_artifacts"] = db.replace_studio_artifacts(studio_rows)

        if reclassify_only:
            re_counts = reclassify_stored_rows(db, config)
            counts.update(re_counts)
        elif full and not local_only:
            def _pull_gmail() -> tuple[dict[str, list[dict]], list[str]]:
                by_account: dict[str, list[dict]] = {}
                errs: list[str] = []

                def _fetch_one_account(label: str, account: str) -> tuple[str, list[dict]]:
                    msgs = fetch_gmail_messages(account)
                    acct_rows: list[dict] = []
                    seen: set[str] = set()
                    for msg in msgs:
                        mid = str(msg.get("id") or "")
                        if not mid or mid in seen:
                            continue
                        seen.add(mid)
                        norm = classify_email(msg, account, label, config, now_iso)
                        if norm is not None:
                            acct_rows.append(norm)
                    return account, acct_rows

                with ThreadPoolExecutor(max_workers=2) as gm_pool:
                    futs = {
                        gm_pool.submit(_fetch_one_account, label, account): (label, account)
                        for label, account in (("lcup", config.lcup_account), ("personal", config.personal_account))
                    }
                    for fut, (label, account) in futs.items():
                        try:
                            acct, acct_rows = fut.result()
                            by_account[acct] = acct_rows
                        except Exception as exc:
                            errs.append(f"Gmail ({label}): {exc}")
                return by_account, errs

            def _pull_calendar() -> tuple[list[dict], list[str]]:
                try:
                    raw_events, cal_errors = fetch_calendar_events(config.personal_account)
                    ev_rows = [
                        classify_calendar_event(ev, cal_id, cal_name, config, now_iso)
                        for cal_id, cal_name, ev in raw_events
                    ]
                    return ev_rows, cal_errors
                except Exception as exc:
                    return [], [f"Calendar: {exc}"]

            def _pull_drive() -> tuple[list[dict], list[str]]:
                try:
                    raw_drive, drv_errors = fetch_drive_radar(config)
                    drv_rows = [
                        classify_drive_file(
                            entry["item"],
                            entry["account"],
                            entry["account_label"],
                            entry["source_label"],
                            entry["folder_subject"],
                            config,
                            now_iso,
                        )
                        for entry in raw_drive
                    ]
                    return drv_rows, drv_errors
                except Exception as exc:
                    return [], [f"Drive: {exc}"]

            with ThreadPoolExecutor(max_workers=3) as pool:
                f_gm = pool.submit(_pull_gmail)
                f_cal = pool.submit(_pull_calendar)
                f_drv = pool.submit(_pull_drive)
                email_rows_by_account, gm_errs = f_gm.result()
                ev_rows, cal_errs = f_cal.result()
                drv_rows, drv_errs = f_drv.result()

            errors.extend(gm_errs)
            errors.extend(cal_errs)
            errors.extend(drv_errs)
            if email_rows_by_account:
                total_emails = 0
                for acct, acct_rows in email_rows_by_account.items():
                    total_emails += db.replace_emails_for_account(acct, acct_rows)
                counts["emails"] = total_emails
            if ev_rows:
                counts["events"] = db.replace_calendar_events(ev_rows)
            if drv_rows:
                total_d, new_d = db.sync_drive_files(drv_rows, sync_id)
                counts["drive_files"] = total_d
                counts["drive_new"] = new_d

        if do_export_html:
            from exporter.static_export import DEFAULT_META_PATH

            prev_drive_url = ""
            if DEFAULT_META_PATH.exists():
                try:
                    prev_drive_url = str(json.loads(DEFAULT_META_PATH.read_text(encoding="utf-8")).get("drive_url") or "")
                except Exception:
                    prev_drive_url = ""

            snap_path = export_snapshot(db, config=config)
            counts["snapshot_path"] = str(snap_path)
            if upload_drive:
                try:
                    up = upload_snapshot_to_drive(
                        snap_path,
                        config.personal_account,
                        config.vt_root_folder_id,
                    )
                    counts["snapshot_drive_url"] = up["url"]
                    save_snapshot_meta(drive_url=up["url"], file_id=up["file_id"])
                    if up["url"] != prev_drive_url:
                        export_snapshot(db, config=config)
                except Exception as exc:
                    errors.append(f"Snapshot Drive upload: {exc}")
            else:
                save_snapshot_meta()

        from collector.goal_deriver import derive_goals_from_db

        counts["goals_derived"] = derive_goals_from_db(db)

        status = "partial" if errors else "success"
        db.finish_sync_run(sync_id, status, counts, error=" | ".join(errors))
        return {"sync_id": sync_id, "status": status, "counts": counts, "errors": errors}
    except Exception as exc:
        db.finish_sync_run(sync_id, "failed", counts, error=str(exc))
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync Personal Command Center data")
    parser.add_argument("--full", action="store_true", help="Sync Gmail, Calendar, Drive, and Studio")
    parser.add_argument("--local-only", action="store_true", help="Scan local lcup-med-studio only")
    parser.add_argument("--reclassify", action="store_true", help="Reclassify existing SQLite rows and rescan local studio")
    parser.add_argument("--export-html", action="store_true", help="Generate portable static HTML snapshot")
    parser.add_argument("--upload-drive", action="store_true", help="Upload static HTML snapshot to Google Drive")
    parser.add_argument("--push-state", action="store_true", help="Push consistent SQLite state snapshot to Drive")
    parser.add_argument("--pull-state", action="store_true", help="Pull SQLite state snapshot from Drive")
    parser.add_argument("--only-if-changed", action="store_true", help="With --push-state, skip upload if local DB has not changed")
    parser.add_argument("--force", action="store_true", help="Force push/pull even if conflict guard triggers")
    args = parser.parse_args()

    from collector.state_sync import pull_state, push_state

    output: dict[str, object] = {}
    if args.pull_state:
        output["pull_state"] = pull_state(force=args.force)

    run_data_sync = (
        args.full
        or args.local_only
        or args.reclassify
        or args.export_html
        or args.upload_drive
        or (not args.pull_state and not args.push_state)
    )
    if run_data_sync:
        sync_res = run_sync(
            full=(args.full or (not args.local_only and not args.reclassify)),
            local_only=args.local_only,
            reclassify_only=args.reclassify,
            do_export_html=args.export_html or args.upload_drive,
            upload_drive=args.upload_drive,
        )
        if not args.pull_state and not args.push_state:
            print(json.dumps(sync_res, indent=2))
            return
        output["sync"] = sync_res

    if args.push_state:
        output["push_state"] = push_state(force=args.force, only_if_changed=args.only_if_changed)

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
