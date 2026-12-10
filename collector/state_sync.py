"""Safe SQLite WAL state push/pull sync via Personal Google Drive."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shutil
import socket
import sqlite3
import tempfile
import urllib.error
import urllib.request
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from collector.config_loader import StudioConfig, load_studio_config
from collector.studio_scanner import scan_studio_work
from collector.workspace_cli import (
    download_drive_file_by_name,
    resolve_drive_subfolder,
    upload_or_update_drive_file,
)
from server.db import DEFAULT_DB_PATH, Database, now_manila_iso

MANILA_TZ = ZoneInfo("Asia/Manila")
DEFAULT_DRIVEFS_SYNC_DIR = pathlib.Path(r"G:\My Drive\VT\Command Center")
STATE_DB_REMOTE_NAME = "command_center_state.db"
STATE_META_REMOTE_NAME = "command_center_state.meta.json"
LOCAL_META_FILENAME = "state_sync_meta.json"
MAX_LOCAL_BACKUPS = 5

REQUIRED_TABLES = {
    "emails",
    "calendar_events",
    "drive_files",
    "studio_artifacts",
    "item_triage",
    "tasks",
    "custom_deadlines",
    "focus_sessions",
    "goals",
    "goal_tasks",
    "sync_runs",
}
USER_STATE_TABLES = (
    "item_triage",
    "tasks",
    "custom_deadlines",
    "focus_sessions",
    "goals",
    "goal_tasks",
)


class StateSyncConflictError(RuntimeError):
    """Raised when pushing or pulling would overwrite newer/unpushed state."""


def resolve_local_drive_sync_dir(config: StudioConfig | None = None) -> pathlib.Path | None:
    """Return local Google Drive for Desktop sync folder if mounted/configured, else None."""
    env_val = os.environ.get("COMMAND_CENTER_DRIVE_SYNC_DIR")
    if env_val is not None:
        stripped = env_val.strip()
        return pathlib.Path(stripped) if stripped else None
    if DEFAULT_DRIVEFS_SYNC_DIR.exists() or DEFAULT_DRIVEFS_SYNC_DIR.parent.exists():
        return DEFAULT_DRIVEFS_SYNC_DIR
    return None


def _atomic_copy_file(src: pathlib.Path, dst: pathlib.Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{dst.name}.", suffix=".tmp", dir=str(dst.parent))
    os.close(fd)
    tmp_path = pathlib.Path(tmp_name)
    try:
        shutil.copy2(src, tmp_path)
        os.replace(tmp_path, dst)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def create_consistent_backup(src_db_path: pathlib.Path, dest_db_path: pathlib.Path) -> str:
    """Create a WAL-consolidated single-file SQLite snapshot and return its SHA-256."""
    dest_db_path.parent.mkdir(parents=True, exist_ok=True)
    if dest_db_path.exists():
        dest_db_path.unlink()

    src_conn = sqlite3.connect(src_db_path, timeout=30.0)
    dst_conn = sqlite3.connect(dest_db_path, timeout=30.0)
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    # Ensure single-file DELETE journal mode with no -wal/-shm sidecars
    clean_conn = sqlite3.connect(dest_db_path, timeout=30.0)
    try:
        clean_conn.execute("PRAGMA journal_mode = DELETE")
        clean_conn.commit()
    finally:
        clean_conn.close()

    return sha256_file(dest_db_path)


def validate_sqlite_snapshot(
    snapshot_path: pathlib.Path,
    expected_sha256: str | None = None,
) -> dict[str, int]:
    """Validate snapshot file integrity, SHA-256, and required tables."""
    if not snapshot_path.exists() or snapshot_path.stat().st_size == 0:
        raise ValueError(f"Snapshot file is missing or empty: {snapshot_path}")

    actual_sha = sha256_file(snapshot_path)
    if expected_sha256 and actual_sha != expected_sha256:
        raise ValueError(
            f"Snapshot SHA-256 mismatch (expected {expected_sha256[:12]}..., got {actual_sha[:12]}...)"
        )

    conn = sqlite3.connect(snapshot_path, timeout=30.0)
    try:
        row = conn.execute("PRAGMA integrity_check").fetchone()
        if not row or str(row[0]).lower() != "ok":
            raise ValueError(f"SQLite integrity_check failed: {row[0] if row else 'empty'}")

        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
        }
        missing = REQUIRED_TABLES - tables
        if missing:
            raise ValueError(f"Snapshot missing required tables: {sorted(missing)}")

        counts: dict[str, int] = {}
        for tbl in USER_STATE_TABLES:
            counts[tbl] = int(conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
        return counts
    finally:
        conn.close()


def is_local_server_running(
    health_url: str = "http://127.0.0.1:8787/api/health",
    timeout: float = 1.5,
) -> bool:
    """Return True if the local Command Center FastAPI server is responding."""
    try:
        with urllib.request.urlopen(health_url, timeout=timeout) as resp:
            if resp.status != 200:
                return False
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("status") == "ok"
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return False


def _local_meta_path(db_path: pathlib.Path) -> pathlib.Path:
    return db_path.parent / LOCAL_META_FILENAME


def _read_local_meta(db_path: pathlib.Path) -> dict[str, Any]:
    p = _local_meta_path(db_path)
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _write_local_meta(db_path: pathlib.Path, meta: dict[str, Any]) -> None:
    p = _local_meta_path(db_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(meta, indent=2), encoding="utf-8")


def _prune_old_backups(backup_dir: pathlib.Path, keep: int = MAX_LOCAL_BACKUPS) -> None:
    if not backup_dir.exists():
        return
    backups = sorted(
        backup_dir.glob("command_center_pre_pull_*.db"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for old in backups[keep:]:
        try:
            old.unlink()
        except OSError:
            pass


def push_state(
    db_path: pathlib.Path | None = None,
    config: StudioConfig | None = None,
    force: bool = False,
    only_if_changed: bool = False,
    drive_sync_dir: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Create a consistent SQLite snapshot and push it via DriveFS (preferred) or gdrive CLI."""
    resolved_db = pathlib.Path(db_path) if db_path else DEFAULT_DB_PATH
    cfg = config or load_studio_config()
    Database(resolved_db)

    local_meta = _read_local_meta(resolved_db)
    if only_if_changed and not force and local_meta.get("local_post_sync_sha256"):
        with tempfile.TemporaryDirectory(prefix="cc_chk_") as chk_str:
            cur_sha = create_consistent_backup(resolved_db, pathlib.Path(chk_str) / "chk.db")
        if cur_sha == local_meta.get("local_post_sync_sha256"):
            return {
                "status": "unchanged",
                "sha256": cur_sha,
                "hostname": socket.gethostname(),
            }

    local_sync_dir = drive_sync_dir if drive_sync_dir is not None else resolve_local_drive_sync_dir(cfg)
    transport = "drivefs" if local_sync_dir is not None else "gdrive_cli"
    folder_id = ""

    with tempfile.TemporaryDirectory(prefix="cc_push_") as tmp_str:
        tmp_dir = pathlib.Path(tmp_str)
        remote_meta_tmp = tmp_dir / "remote_meta.json"
        if local_sync_dir is not None:
            local_sync_dir.mkdir(parents=True, exist_ok=True)
            remote_meta_path = local_sync_dir / STATE_META_REMOTE_NAME
            if not force and remote_meta_path.exists():
                remote_meta = json.loads(remote_meta_path.read_text(encoding="utf-8"))
                remote_sha = str(remote_meta.get("sha256") or "")
                if remote_sha and remote_sha != local_meta.get("remote_sha256"):
                    raise StateSyncConflictError(
                        f"Remote Drive state was updated by {remote_meta.get('hostname', 'another PC')} "
                        f"at {remote_meta.get('pushed_at', 'unknown time')}. "
                        "Run --pull-state first, or pass --force to overwrite."
                    )
        else:
            folder_id = resolve_drive_subfolder(
                personal_account=cfg.personal_account,
                parent_folder_id=cfg.vt_root_folder_id,
                subfolder_name="Command Center",
                create_if_missing=True,
            )
            if not force and download_drive_file_by_name(
                STATE_META_REMOTE_NAME,
                remote_meta_tmp,
                cfg.personal_account,
                folder_id,
            ):
                remote_meta = json.loads(remote_meta_tmp.read_text(encoding="utf-8"))
                remote_sha = str(remote_meta.get("sha256") or "")
                if remote_sha and remote_sha != local_meta.get("remote_sha256"):
                    raise StateSyncConflictError(
                        f"Remote Drive state was updated by {remote_meta.get('hostname', 'another PC')} "
                        f"at {remote_meta.get('pushed_at', 'unknown time')}. "
                        "Run --pull-state first, or pass --force to overwrite."
                    )

        snap_db = tmp_dir / STATE_DB_REMOTE_NAME
        sha = create_consistent_backup(resolved_db, snap_db)
        counts = validate_sqlite_snapshot(snap_db, expected_sha256=sha)
        pushed_at = now_manila_iso()
        hostname = socket.gethostname()

        meta_payload = {
            "schema_version": 1,
            "pushed_at": pushed_at,
            "hostname": hostname,
            "sha256": sha,
            "counts": counts,
            "db_size_bytes": snap_db.stat().st_size,
        }
        snap_meta = tmp_dir / STATE_META_REMOTE_NAME
        snap_meta.write_text(json.dumps(meta_payload, indent=2), encoding="utf-8")

        if local_sync_dir is not None:
            _atomic_copy_file(snap_db, local_sync_dir / STATE_DB_REMOTE_NAME)
            _atomic_copy_file(snap_meta, local_sync_dir / STATE_META_REMOTE_NAME)
            db_upload = {"url": str(local_sync_dir / STATE_DB_REMOTE_NAME)}
            meta_upload = {"url": str(local_sync_dir / STATE_META_REMOTE_NAME)}
        else:
            db_upload = upload_or_update_drive_file(snap_db, cfg.personal_account, folder_id)
            meta_upload = upload_or_update_drive_file(snap_meta, cfg.personal_account, folder_id)

    _write_local_meta(
        resolved_db,
        {
            "remote_sha256": sha,
            "local_post_sync_sha256": sha,
            "last_action": "push",
            "synced_at": pushed_at,
            "hostname": hostname,
            "folder_id": folder_id,
            "transport": transport,
            "sync_dir": str(local_sync_dir) if local_sync_dir is not None else "",
        },
    )

    return {
        "status": "pushed",
        "transport": transport,
        "sha256": sha,
        "pushed_at": pushed_at,
        "hostname": hostname,
        "counts": counts,
        "folder_id": folder_id,
        "sync_dir": str(local_sync_dir) if local_sync_dir is not None else "",
        "db_url": db_upload.get("url", ""),
        "meta_url": meta_upload.get("url", ""),
    }


def pull_state(
    db_path: pathlib.Path | None = None,
    config: StudioConfig | None = None,
    force: bool = False,
    check_server: bool = True,
    rescan_local_studio: bool = True,
    drive_sync_dir: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Download and validate the SQLite state snapshot via DriveFS (preferred) or gdrive CLI."""
    if check_server and is_local_server_running():
        raise RuntimeError(
            "Local Command Center server is running on 127.0.0.1:8787. "
            "Stop it first (or run scripts/sync_pc.ps1 -Mode Pull) before pulling state."
        )

    resolved_db = pathlib.Path(db_path) if db_path else DEFAULT_DB_PATH
    cfg = config or load_studio_config()
    local_sync_dir = drive_sync_dir if drive_sync_dir is not None else resolve_local_drive_sync_dir(cfg)
    transport = "drivefs" if local_sync_dir is not None else "gdrive_cli"
    folder_id = ""

    local_meta = _read_local_meta(resolved_db)
    with tempfile.TemporaryDirectory(prefix="cc_pull_") as tmp_str:
        tmp_dir = pathlib.Path(tmp_str)
        tmp_meta = tmp_dir / STATE_META_REMOTE_NAME
        tmp_db = tmp_dir / STATE_DB_REMOTE_NAME

        if local_sync_dir is not None:
            src_meta = local_sync_dir / STATE_META_REMOTE_NAME
            src_db = local_sync_dir / STATE_DB_REMOTE_NAME
            if not src_meta.exists():
                raise FileNotFoundError(
                    f"Remote state metadata '{STATE_META_REMOTE_NAME}' not found in DriveFS folder {local_sync_dir}. "
                    "Run --push-state from your primary PC first."
                )
            if not src_db.exists():
                raise FileNotFoundError(
                    f"Remote state database '{STATE_DB_REMOTE_NAME}' not found in DriveFS folder {local_sync_dir}."
                )
            shutil.copy2(src_meta, tmp_meta)
            shutil.copy2(src_db, tmp_db)
        else:
            folder_id = resolve_drive_subfolder(
                personal_account=cfg.personal_account,
                parent_folder_id=cfg.vt_root_folder_id,
                subfolder_name="Command Center",
                create_if_missing=False,
            )
            if not download_drive_file_by_name(STATE_META_REMOTE_NAME, tmp_meta, cfg.personal_account, folder_id):
                raise FileNotFoundError(
                    f"Remote state metadata '{STATE_META_REMOTE_NAME}' not found in Drive folder {folder_id}. "
                    "Run --push-state from your primary PC first."
                )
            if not download_drive_file_by_name(STATE_DB_REMOTE_NAME, tmp_db, cfg.personal_account, folder_id):
                raise FileNotFoundError(
                    f"Remote state database '{STATE_DB_REMOTE_NAME}' not found in Drive folder {folder_id}."
                )

        remote_meta = json.loads(tmp_meta.read_text(encoding="utf-8"))
        remote_sha = str(remote_meta.get("sha256") or "")
        counts = validate_sqlite_snapshot(tmp_db, expected_sha256=remote_sha or None)

        if resolved_db.exists() and not force:
            local_check_tmp = tmp_dir / "local_check.db"
            local_current_sha = create_consistent_backup(resolved_db, local_check_tmp)
            if (
                remote_sha
                and local_meta.get("remote_sha256") == remote_sha
                and local_current_sha == local_meta.get("local_post_sync_sha256")
            ):
                return {
                    "status": "up_to_date",
                    "transport": transport,
                    "remote_sha256": remote_sha,
                    "remote_hostname": remote_meta.get("hostname", ""),
                    "pushed_at": remote_meta.get("pushed_at", ""),
                }
            if local_meta and local_current_sha != local_meta.get("local_post_sync_sha256"):
                raise StateSyncConflictError(
                    "Local database has unpushed edits since the last sync. "
                    "Push first or pass --force to overwrite (a local backup will still be saved)."
                )

        backup_path_str = ""
        if resolved_db.exists():
            backup_dir = resolved_db.parent / "backups"
            stamp = datetime.now(MANILA_TZ).strftime("%Y%m%d_%H%M%S")
            backup_path = backup_dir / f"command_center_pre_pull_{stamp}.db"
            create_consistent_backup(resolved_db, backup_path)
            _prune_old_backups(backup_dir)
            backup_path_str = str(backup_path)

        import gc

        gc.collect()
        for suffix in ("-wal", "-shm"):
            sidecar = pathlib.Path(f"{resolved_db}{suffix}")
            if sidecar.exists():
                sidecar.unlink()

        resolved_db.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tmp_db, resolved_db)

    db = Database(resolved_db)
    if rescan_local_studio:
        studio_rows = scan_studio_work(cfg)
        db.replace_studio_artifacts(studio_rows)

    with tempfile.TemporaryDirectory(prefix="cc_post_") as post_tmp:
        post_sha = create_consistent_backup(resolved_db, pathlib.Path(post_tmp) / "post.db")

    _write_local_meta(
        resolved_db,
        {
            "remote_sha256": remote_sha,
            "local_post_sync_sha256": post_sha,
            "last_action": "pull",
            "synced_at": now_manila_iso(),
            "hostname": socket.gethostname(),
            "folder_id": folder_id,
            "transport": transport,
            "sync_dir": str(local_sync_dir) if local_sync_dir is not None else "",
        },
    )

    return {
        "status": "pulled",
        "transport": transport,
        "remote_sha256": remote_sha,
        "remote_hostname": remote_meta.get("hostname", ""),
        "pushed_at": remote_meta.get("pushed_at", ""),
        "backup_path": backup_path_str,
        "counts": counts,
    }
