"""Unit tests for safe SQLite WAL state push/pull sync."""

from __future__ import annotations

import json
import pathlib
import shutil
import sqlite3

import pytest

from collector import state_sync
from collector.config_loader import StudioConfig
from server.db import Database


def _make_config(tmp_path: pathlib.Path) -> StudioConfig:
    studio_root = tmp_path / "lcup-med-studio"
    (studio_root / "work").mkdir(parents=True, exist_ok=True)
    return StudioConfig(
        studio_root=studio_root,
        personal_account="personal@example.com",
        lcup_account="lcup@email.edu",
        timezone="Asia/Manila",
        vt_root_folder_id="root-folder-123",
        professor_allowlist=set(),
        subjects=[],
        watched_drive_folders=[],
    )


def _mock_drive(monkeypatch: pytest.MonkeyPatch, remote_store: dict[str, bytes]) -> None:
    monkeypatch.setattr(state_sync, "resolve_local_drive_sync_dir", lambda *a, **kw: None)
    monkeypatch.setattr(state_sync, "resolve_drive_subfolder", lambda **kwargs: "cmd-folder-456")

    def fake_upload(local_path: pathlib.Path, personal_account: str, folder_id: str) -> dict[str, str]:
        remote_store[local_path.name] = local_path.read_bytes()
        return {"folder_id": folder_id, "file_id": f"id-{local_path.name}", "url": f"https://drive/{local_path.name}"}

    def fake_download(remote_name: str, dest_path: pathlib.Path, personal_account: str, folder_id: str) -> bool:
        if remote_name not in remote_store:
            return False
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        dest_path.write_bytes(remote_store[remote_name])
        return True

    monkeypatch.setattr(state_sync, "upload_or_update_drive_file", fake_upload)
    monkeypatch.setattr(state_sync, "download_drive_file_by_name", fake_download)


def test_consistent_backup_and_validate(tmp_path: pathlib.Path) -> None:
    db_path = tmp_path / "data" / "command_center.db"
    db = Database(db_path)
    db.create_task("Review Renal Patho", subject_tag="Pathology")
    db.upsert_triage("email", "msg-1", pinned=1)

    snap_path = tmp_path / "snap.db"
    sha = state_sync.create_consistent_backup(db_path, snap_path)
    counts = state_sync.validate_sqlite_snapshot(snap_path, expected_sha256=sha)
    assert counts["tasks"] == 1
    assert counts["item_triage"] == 1


def test_push_state_conflict_and_force(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    remote_store: dict[str, bytes] = {}
    _mock_drive(monkeypatch, remote_store)
    cfg = _make_config(tmp_path)

    db_path = tmp_path / "data" / "command_center.db"
    db = Database(db_path)
    db.create_task("Initial task")

    res1 = state_sync.push_state(db_path=db_path, config=cfg)
    assert res1["status"] == "pushed"
    assert state_sync.STATE_DB_REMOTE_NAME in remote_store
    assert state_sync.STATE_META_REMOTE_NAME in remote_store

    # only_if_changed skips upload when DB has not changed
    res_unchanged = state_sync.push_state(db_path=db_path, config=cfg, only_if_changed=True)
    assert res_unchanged["status"] == "unchanged"

    # Repeat push from same PC succeeds
    db.create_task("Second task")
    res2 = state_sync.push_state(db_path=db_path, config=cfg, only_if_changed=True)
    assert res2["counts"]["tasks"] == 2

    # Simulate another PC pushing a newer remote meta
    remote_meta = json.loads(remote_store[state_sync.STATE_META_REMOTE_NAME].decode("utf-8"))
    remote_meta["sha256"] = "deadbeef" * 8
    remote_meta["hostname"] = "OTHER-PC"
    remote_store[state_sync.STATE_META_REMOTE_NAME] = json.dumps(remote_meta).encode("utf-8")

    with pytest.raises(state_sync.StateSyncConflictError, match="OTHER-PC"):
        state_sync.push_state(db_path=db_path, config=cfg)

    res3 = state_sync.push_state(db_path=db_path, config=cfg, force=True)
    assert res3["status"] == "pushed"


def test_pull_state_happy_path_backup_and_up_to_date(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    remote_store: dict[str, bytes] = {}
    _mock_drive(monkeypatch, remote_store)
    cfg = _make_config(tmp_path)

    # PC 1 creates and pushes state
    pc1_db = tmp_path / "pc1" / "command_center.db"
    db1 = Database(pc1_db)
    db1.create_task("Synced task from PC1")
    state_sync.push_state(db_path=pc1_db, config=cfg)

    # PC 2 has existing local DB and pulls
    pc2_db = tmp_path / "pc2" / "command_center.db"
    db2 = Database(pc2_db)
    db2.create_task("Old local task on PC2")
    # Simulate clean last-sync state so conflict guard doesn't block
    snap_tmp = tmp_path / "pc2_snap.db"
    sha2 = state_sync.create_consistent_backup(pc2_db, snap_tmp)
    state_sync._write_local_meta(
        pc2_db,
        {"remote_sha256": "old", "local_post_sync_sha256": sha2},
    )

    res = state_sync.pull_state(db_path=pc2_db, config=cfg, check_server=False, rescan_local_studio=True)
    assert res["status"] == "pulled"
    assert res["backup_path"]
    assert pathlib.Path(res["backup_path"]).exists()

    restored = Database(pc2_db)
    tasks = restored.list_tasks()
    assert [t["title"] for t in tasks] == ["Synced task from PC1"]

    # Second pull should report up_to_date even after rescan_local_studio=True
    res_again = state_sync.pull_state(db_path=pc2_db, config=cfg, check_server=False, rescan_local_studio=True)
    assert res_again["status"] == "up_to_date"


def test_pull_state_guards_server_and_unpushed_edits(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> None:
    remote_store: dict[str, bytes] = {}
    _mock_drive(monkeypatch, remote_store)
    cfg = _make_config(tmp_path)

    pc1_db = tmp_path / "pc1" / "command_center.db"
    Database(pc1_db).create_task("Remote task")
    state_sync.push_state(db_path=pc1_db, config=cfg)

    pc2_db = tmp_path / "pc2" / "command_center.db"
    db2 = Database(pc2_db)
    state_sync._write_local_meta(pc2_db, {"remote_sha256": "old", "local_post_sync_sha256": "old-sha"})
    db2.create_task("Unpushed local edit")

    monkeypatch.setattr(state_sync, "is_local_server_running", lambda: True)
    with pytest.raises(RuntimeError, match="127.0.0.1:8787"):
        state_sync.pull_state(db_path=pc2_db, config=cfg, check_server=True)

    monkeypatch.setattr(state_sync, "is_local_server_running", lambda: False)
    with pytest.raises(state_sync.StateSyncConflictError, match="unpushed edits"):
        state_sync.pull_state(db_path=pc2_db, config=cfg, check_server=True)

    res = state_sync.pull_state(db_path=pc2_db, config=cfg, force=True, check_server=True)
    assert res["status"] == "pulled"
    assert [t["title"] for t in Database(pc2_db).list_tasks()] == ["Remote task"]


def test_drivefs_state_sync_push_pull_and_conflict(tmp_path: pathlib.Path) -> None:
    cfg = _make_config(tmp_path)
    drivefs_dir = tmp_path / "drivefs_cc"

    pc1_db = tmp_path / "pc1" / "command_center.db"
    Database(pc1_db).create_task("DriveFS synced task")
    res1 = state_sync.push_state(db_path=pc1_db, config=cfg, drive_sync_dir=drivefs_dir)
    assert res1["status"] == "pushed"
    assert res1["transport"] == "drivefs"
    assert (drivefs_dir / state_sync.STATE_DB_REMOTE_NAME).exists()
    assert (drivefs_dir / state_sync.STATE_META_REMOTE_NAME).exists()

    res_unchanged = state_sync.push_state(db_path=pc1_db, config=cfg, only_if_changed=True, drive_sync_dir=drivefs_dir)
    assert res_unchanged["status"] == "unchanged"

    pc2_db = tmp_path / "pc2" / "command_center.db"
    res_pull = state_sync.pull_state(
        db_path=pc2_db,
        config=cfg,
        check_server=False,
        rescan_local_studio=False,
        drive_sync_dir=drivefs_dir,
    )
    assert res_pull["status"] == "pulled"
    assert res_pull["transport"] == "drivefs"
    assert [t["title"] for t in Database(pc2_db).list_tasks()] == ["DriveFS synced task"]

    res_again = state_sync.pull_state(
        db_path=pc2_db,
        config=cfg,
        check_server=False,
        rescan_local_studio=False,
        drive_sync_dir=drivefs_dir,
    )
    assert res_again["status"] == "up_to_date"

    Database(pc2_db).create_task("PC2 local edit")
    with pytest.raises(state_sync.StateSyncConflictError, match="unpushed edits"):
        state_sync.pull_state(
            db_path=pc2_db,
            config=cfg,
            check_server=False,
            rescan_local_studio=False,
            drive_sync_dir=drivefs_dir,
        )
