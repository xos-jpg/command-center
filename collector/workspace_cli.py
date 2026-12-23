"""Antigravity Workspace CLI wrappers (gmail, gcalendar, gdrive)."""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from collector.config_loader import StudioConfig

MANILA_TZ = ZoneInfo("Asia/Manila")

_PLUGINS_ROOT = pathlib.Path.home() / ".gemini" / "config" / "plugins"
_CLI_FALLBACKS = {
    "gmail": str(_PLUGINS_ROOT / "gmail" / "skills" / "gmail" / "scripts" / "gmail.cmd"),
    "gcalendar": str(_PLUGINS_ROOT / "gcalendar" / "skills" / "gcalendar" / "scripts" / "gcalendar.cmd"),
    "gdrive": str(_PLUGINS_ROOT / "gdrive" / "skills" / "gdrive" / "scripts" / "gdrive.cmd"),
}


def _no_window_kwargs() -> dict[str, Any]:
    """Suppress console windows when invoked from a console-free pythonw.exe host."""
    kwargs: dict[str, Any] = {
        "creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0),
        "stdin": subprocess.DEVNULL,
    }
    if hasattr(subprocess, "STARTUPINFO"):
        si = subprocess.STARTUPINFO()
        si.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", 0)
        si.wShowWindow = getattr(subprocess, "SW_HIDE", 0)
        kwargs["startupinfo"] = si
    return kwargs


def resolve_cli(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    plugin_dir = _PLUGINS_ROOT / name
    if plugin_dir.exists():
        for exe_path in plugin_dir.rglob(f"{name}.exe"):
            return str(exe_path)
    fb = _CLI_FALLBACKS.get(name, "")
    if fb and pathlib.Path(fb).exists():
        subprocess.run([fb, "--version"], capture_output=True, text=True, check=False, **_no_window_kwargs())
        found = shutil.which(name)
        if found:
            return found
        return fb
    raise RuntimeError(f"{name} CLI not found on PATH.")


def run_cli_raw(
    cli: str,
    account: str,
    args: list[str],
    timeout: int = 90,
    as_json: bool = True,
) -> str:
    exe = resolve_cli(cli)
    env = os.environ.copy()
    env["AGY_ACCOUNT"] = account
    cmd = [exe, *args, "--json"] if as_json else [exe, *args]
    last_err = ""
    for attempt in range(3):
        proc = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            **_no_window_kwargs(),
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
        last_err = proc.stderr.strip() or proc.stdout.strip()
        transient = (
            "RATE_LIMIT_EXCEEDED",
            "rateLimitExceeded",
            "429",
            "SEC_E_UNTRUSTED_ROOT",
            "failed to download",
            "connection reset",
            "unexpected EOF",
        )
        if any(tok in last_err for tok in transient):
            time.sleep(2.0 * (attempt + 1))
            continue
        break
    raise RuntimeError(f"{cli} {' '.join(args)} ({account}) failed: {last_err}")


def run_cli_json(cli: str, account: str, args: list[str], timeout: int = 90) -> Any:
    raw = run_cli_raw(cli, account, args, timeout=timeout)
    if not raw:
        return []
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


def fetch_gmail_messages(account: str) -> list[dict[str, Any]]:
    """Fetch recent inbox and unread messages using gmail readonly read."""
    by_id: dict[str, dict[str, Any]] = {}
    queries = [
        ("in:inbox newer_than:14d -category:promotions -category:social", "35"),
        ("in:inbox is:unread newer_than:21d -category:promotions -category:social", "25"),
    ]
    for query, max_n in queries:
        items = run_cli_json("gmail", account, ["readonly", "read", query, "--max", max_n], timeout=90)
        if isinstance(items, list):
            for msg in items:
                if isinstance(msg, dict) and msg.get("id"):
                    by_id[str(msg["id"])] = msg
    return list(by_id.values())


def fetch_calendar_events(
    account: str,
    lookback_days: int = 1,
    lookahead_days: int = 45,
) -> tuple[list[tuple[str, str, dict[str, Any]]], list[str]]:
    """Fetch events across all accessible calendars on the connected Calendar account."""
    errors: list[str] = []
    calendars = run_cli_json("gcalendar", account, ["readonly", "calendars"], timeout=60)
    if not isinstance(calendars, list):
        return [], ["Unexpected calendars payload"]

    now = datetime.now(MANILA_TZ)
    start_iso = (now - timedelta(days=lookback_days)).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    end_iso = (now + timedelta(days=lookahead_days)).replace(hour=23, minute=59, second=59, microsecond=0).isoformat()

    collected: list[tuple[str, str, dict[str, Any]]] = []
    seen_keys: set[tuple[str, str]] = set()
    active_cals = [
        (str(cal.get("id") or ""), str(cal.get("summary") or cal.get("id") or ""))
        for cal in calendars
        if cal.get("id") and cal.get("selected", True)
    ]

    def _fetch_one_cal(cal_id: str, cal_name: str) -> list[tuple[str, str, dict[str, Any]]]:
        events = run_cli_json(
            "gcalendar",
            account,
            ["readonly", "events", "--cal", cal_id, "--start", start_iso, "--end", end_iso, "--max", "100"],
            timeout=60,
        )
        out: list[tuple[str, str, dict[str, Any]]] = []
        if isinstance(events, list):
            for ev in events:
                if isinstance(ev, dict) and ev.get("id"):
                    out.append((cal_id, cal_name, ev))
        return out

    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = {pool.submit(_fetch_one_cal, cid, cname): (cid, cname) for cid, cname in active_cals}
        for fut in as_completed(futs):
            cid, cname = futs[fut]
            try:
                for cal_id, cal_name, ev in fut.result():
                    key = (cal_id, str(ev["id"]))
                    if key not in seen_keys:
                        seen_keys.add(key)
                        collected.append((cal_id, cal_name, ev))
            except Exception as exc:
                errors.append(f"Calendar {cname}: {exc}")
    return collected, errors


def fetch_drive_radar(config: StudioConfig) -> tuple[list[dict[str, Any]], list[str]]:
    """Fetch recent Drive items and key watched YL3 folder drops from both accounts."""
    errors: list[str] = []
    # Deduplicate by (file_id) keeping richer folder metadata when present
    by_id: dict[str, dict[str, Any]] = {}

    def _fetch_recent(account_label: str, account: str) -> list[dict[str, Any]]:
        recent = run_cli_json("gdrive", account, ["readonly", "recent", "--max", "25"], timeout=60)
        out: list[dict[str, Any]] = []
        if isinstance(recent, list):
            for item in recent:
                if isinstance(item, dict) and item.get("id"):
                    out.append({
                        "item": item,
                        "account": account,
                        "account_label": account_label,
                        "source_label": f"Recent ({account_label.upper()})",
                        "folder_subject": "General",
                    })
        return out

    def _fetch_folder(folder: dict[str, str], idx: int) -> list[dict[str, Any]]:
        if idx > 0:
            time.sleep(0.15 * (idx % 3))
        items = run_cli_json(
            "gdrive",
            folder["account"],
            ["readonly", "ls", folder["folder_id"], "--max", "25"],
            timeout=60,
        )
        out: list[dict[str, Any]] = []
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict) and item.get("id"):
                    out.append({
                        "item": item,
                        "account": folder["account"],
                        "account_label": folder["account_label"],
                        "source_label": folder["label"],
                        "folder_subject": folder["subject"],
                    })
        return out

    with ThreadPoolExecutor(max_workers=3) as pool:
        rec_futs = {
            pool.submit(_fetch_recent, lbl, acc): lbl
            for lbl, acc in (("lcup", config.lcup_account), ("personal", config.personal_account))
        }
        for fut in as_completed(rec_futs):
            lbl = rec_futs[fut]
            try:
                for entry in fut.result():
                    fid = str(entry["item"]["id"])
                    if fid not in by_id:
                        by_id[fid] = entry
            except Exception as exc:
                errors.append(f"Drive recent ({lbl}): {exc}")

        fld_futs = {
            pool.submit(_fetch_folder, folder, idx): folder
            for idx, folder in enumerate(config.watched_drive_folders)
        }
        for fut in as_completed(fld_futs):
            folder = fld_futs[fut]
            try:
                for entry in fut.result():
                    fid = str(entry["item"]["id"])
                    by_id[fid] = entry
            except Exception as exc:
                errors.append(f"Drive folder {folder['label']}: {exc}")

    return list(by_id.values()), errors


def resolve_drive_subfolder(
    personal_account: str,
    parent_folder_id: str,
    subfolder_name: str = "Command Center",
    create_if_missing: bool = True,
) -> str:
    """Resolve (and optionally create) a named subfolder inside parent_folder_id."""
    children = run_cli_json(
        "gdrive",
        personal_account,
        ["readonly", "ls", parent_folder_id, "--max", "50"],
        timeout=60,
    )
    folder_id = ""
    if isinstance(children, list):
        for it in children:
            if it.get("name") == subfolder_name and it.get("mimeType") == "application/vnd.google-apps.folder":
                folder_id = str(it["id"])
                break

    if not folder_id and create_if_missing:
        created = run_cli_json(
            "gdrive",
            personal_account,
            ["mutate", "mkdir", subfolder_name, "--parent", parent_folder_id],
            timeout=60,
        )
        if isinstance(created, dict) and created.get("id"):
            folder_id = str(created["id"])
        else:
            refreshed = run_cli_json(
                "gdrive",
                personal_account,
                ["readonly", "ls", parent_folder_id, "--max", "50"],
                timeout=60,
            )
            if isinstance(refreshed, list):
                for it in refreshed:
                    if it.get("name") == subfolder_name and it.get("mimeType") == "application/vnd.google-apps.folder":
                        folder_id = str(it["id"])
                        break
    if not folder_id:
        raise RuntimeError(f"Could not resolve '{subfolder_name}' folder inside {parent_folder_id}")
    return folder_id


def find_drive_file_in_folder(
    personal_account: str,
    folder_id: str,
    remote_name: str,
) -> dict[str, Any] | None:
    """Return the first non-folder item with exact name remote_name inside folder_id."""
    sub_items = run_cli_json(
        "gdrive",
        personal_account,
        ["readonly", "ls", folder_id, "--max", "100"],
        timeout=60,
    )
    if isinstance(sub_items, list):
        for it in sub_items:
            if (
                isinstance(it, dict)
                and it.get("name") == remote_name
                and it.get("mimeType") != "application/vnd.google-apps.folder"
            ):
                return it
    return None


def upload_or_update_drive_file(
    local_path: pathlib.Path,
    personal_account: str,
    folder_id: str,
) -> dict[str, str]:
    """Upload local_path into folder_id or update the existing file with the same name in place."""
    existing = find_drive_file_in_folder(personal_account, folder_id, local_path.name)
    existing_id = str(existing["id"]) if existing and existing.get("id") else ""

    if existing_id:
        res = run_cli_json(
            "gdrive",
            personal_account,
            ["mutate", "update", existing_id, str(local_path)],
            timeout=120,
        )
    else:
        res = run_cli_json(
            "gdrive",
            personal_account,
            ["mutate", "upload", str(local_path), "--parent", folder_id],
            timeout=120,
        )

    fid = existing_id
    if isinstance(res, dict) and (res.get("id") or res.get("fileId")):
        fid = str(res.get("id") or res.get("fileId"))
    elif isinstance(res, list) and res and isinstance(res[0], dict):
        fid = str(res[0].get("id") or res[0].get("fileId") or fid)

    if not fid:
        refreshed = find_drive_file_in_folder(personal_account, folder_id, local_path.name)
        if refreshed and refreshed.get("id"):
            fid = str(refreshed["id"])

    return {
        "folder_id": folder_id,
        "file_id": fid,
        "url": f"https://drive.google.com/file/d/{fid}/view" if fid else f"https://drive.google.com/drive/folders/{folder_id}",
    }


def download_drive_file_by_name(
    remote_name: str,
    dest_path: pathlib.Path,
    personal_account: str,
    folder_id: str,
) -> bool:
    """Download remote_name from folder_id to dest_path. Returns False if not found."""
    item = find_drive_file_in_folder(personal_account, folder_id, remote_name)
    if not item or not item.get("id"):
        return False
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    run_cli_raw(
        "gdrive",
        personal_account,
        ["readonly", "download", str(item["id"]), "--out", str(dest_path)],
        timeout=120,
        as_json=False,
    )
    return dest_path.exists()


def upload_snapshot_to_drive(
    local_html_path: pathlib.Path,
    personal_account: str,
    vt_root_folder_id: str,
    subfolder_name: str = "Command Center",
) -> dict[str, str]:
    """Ensure Command Center subfolder exists inside vt_root_folder_id and upload/update snapshot HTML."""
    folder_id = resolve_drive_subfolder(
        personal_account=personal_account,
        parent_folder_id=vt_root_folder_id,
        subfolder_name=subfolder_name,
        create_if_missing=True,
    )
    return upload_or_update_drive_file(local_html_path, personal_account, folder_id)
