"""Unit tests for the silent pythonw launcher and console-free background push."""

from __future__ import annotations

import pathlib
import subprocess
import sys

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from server import desktop_shell, launcher


def test_no_window_flags_never_sets_detached_process() -> None:
    create_no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    detached_process = getattr(subprocess, "DETACHED_PROCESS", 0)
    new_group = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)

    flags_default = launcher._no_window_flags()
    flags_group = launcher._no_window_flags(new_group=True)

    assert (flags_default & create_no_window) == create_no_window
    assert (flags_group & create_no_window) == create_no_window
    assert (flags_group & new_group) == new_group
    if detached_process:
        assert (flags_default & detached_process) == 0
        assert (flags_group & detached_process) == 0


def test_launch_cold_start_syncs_starts_server_and_launches_desktop_shell(
    tmp_path: pathlib.Path, monkeypatch
) -> None:
    calls: list[tuple[str, object]] = []

    monkeypatch.setattr(launcher, "is_server_ready", lambda timeout=2.0: False)
    monkeypatch.setattr(launcher, "run_auto_sync", lambda root: calls.append(("sync", root)))
    monkeypatch.setattr(launcher, "start_server", lambda root: calls.append(("server", root)))
    monkeypatch.setattr(launcher, "can_use_desktop_shell", lambda: True)

    popen_calls: list[dict[str, object]] = []

    def fake_popen(cmd, **kwargs):
        popen_calls.append({"cmd": cmd, "kwargs": kwargs})
        return None

    monkeypatch.setattr(launcher.subprocess, "Popen", fake_popen)

    rc = launcher.launch(browser=False, skip_auto_sync=False, project_root=tmp_path)
    assert rc == 0
    assert calls == [("sync", tmp_path), ("server", tmp_path)]
    assert len(popen_calls) == 1
    assert popen_calls[0]["cmd"][1:] == ["-m", "server.desktop_shell"]
    flags = int(popen_calls[0]["kwargs"]["creationflags"])
    assert (flags & getattr(subprocess, "CREATE_NO_WINDOW", 0)) == getattr(subprocess, "CREATE_NO_WINDOW", 0)
    if getattr(subprocess, "DETACHED_PROCESS", 0):
        assert (flags & subprocess.DETACHED_PROCESS) == 0


def test_launch_warm_start_skips_sync_and_server(tmp_path: pathlib.Path, monkeypatch) -> None:
    monkeypatch.setattr(launcher, "is_server_ready", lambda timeout=2.0: True)
    monkeypatch.setattr(
        launcher,
        "run_auto_sync",
        lambda _root: (_ for _ in ()).throw(AssertionError("run_auto_sync should not run")),
    )
    monkeypatch.setattr(
        launcher,
        "start_server",
        lambda _root: (_ for _ in ()).throw(AssertionError("start_server should not run")),
    )
    monkeypatch.setattr(launcher, "can_use_desktop_shell", lambda: True)

    launched: list[list[str]] = []
    monkeypatch.setattr(launcher.subprocess, "Popen", lambda cmd, **kwargs: launched.append(cmd))

    rc = launcher.launch(project_root=tmp_path)
    assert rc == 0
    assert len(launched) == 1
    assert launched[0][1:] == ["-m", "server.desktop_shell"]


def test_launch_skip_auto_sync_on_cold_start(tmp_path: pathlib.Path, monkeypatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(launcher, "is_server_ready", lambda timeout=2.0: False)
    monkeypatch.setattr(
        launcher,
        "run_auto_sync",
        lambda _root: (_ for _ in ()).throw(AssertionError("run_auto_sync should be skipped")),
    )
    monkeypatch.setattr(launcher, "start_server", lambda _root: calls.append("server"))
    monkeypatch.setattr(launcher, "launch_client", lambda **kwargs: calls.append("client"))

    rc = launcher.launch(skip_auto_sync=True, project_root=tmp_path)
    assert rc == 0
    assert calls == ["server", "client"]


def test_launch_client_browser_mode_and_fallback(tmp_path: pathlib.Path, monkeypatch) -> None:
    fake_chrome = tmp_path / "chrome.exe"
    fake_chrome.write_text("", encoding="utf-8")
    monkeypatch.setattr(launcher, "BROWSER_CANDIDATES", (str(fake_chrome),))

    popen_cmds: list[list[str]] = []
    monkeypatch.setattr(launcher.subprocess, "Popen", lambda cmd, **kwargs: popen_cmds.append(cmd))

    launcher.launch_client(browser=True, project_root=tmp_path)
    assert popen_cmds == [[str(fake_chrome), f"--app={launcher.APP_URL}"]]

    # When no browser binary exists and webview is unavailable, fall back to webbrowser.open
    monkeypatch.setattr(launcher, "BROWSER_CANDIDATES", (str(tmp_path / "missing.exe"),))
    monkeypatch.setattr(launcher, "can_use_desktop_shell", lambda: False)
    opened: list[str] = []
    monkeypatch.setattr(launcher.webbrowser, "open", lambda url: opened.append(url) or True)

    launcher.launch_client(browser=False, project_root=tmp_path)
    assert opened == [launcher.APP_URL]


def test_run_auto_sync_logs_exception_without_raising(tmp_path: pathlib.Path, monkeypatch) -> None:
    sync_script = tmp_path / "scripts" / "sync_pc.ps1"
    sync_script.parent.mkdir(parents=True, exist_ok=True)
    sync_script.write_text("# dummy", encoding="utf-8")

    def boom(*args, **kwargs):
        raise OSError("powershell missing")

    monkeypatch.setattr(launcher.subprocess, "run", boom)

    launcher.run_auto_sync(tmp_path)

    log_text = (tmp_path / "data" / "autosync.log").read_text(encoding="utf-8")
    assert "Auto-pull skipped/failed: powershell missing" in log_text


def test_desktop_shell_background_push_uses_no_window_without_detached_process(
    tmp_path: pathlib.Path, monkeypatch
) -> None:
    sync_script = tmp_path / "collector" / "sync.py"
    sync_script.parent.mkdir(parents=True, exist_ok=True)
    sync_script.write_text("", encoding="utf-8")

    monkeypatch.delenv("COMMAND_CENTER_DISABLE_AUTO_SYNC", raising=False)
    monkeypatch.setattr(desktop_shell, "PROJECT_ROOT", tmp_path)

    popen_calls: list[dict[str, object]] = []
    monkeypatch.setattr(
        desktop_shell.subprocess,
        "Popen",
        lambda cmd, **kwargs: popen_calls.append({"cmd": cmd, "kwargs": kwargs}),
    )

    desktop_shell._trigger_background_push()
    assert len(popen_calls) == 1
    kwargs = popen_calls[0]["kwargs"]
    flags = int(kwargs["creationflags"])
    assert (flags & getattr(subprocess, "CREATE_NO_WINDOW", 0)) == getattr(subprocess, "CREATE_NO_WINDOW", 0)
    if getattr(subprocess, "DETACHED_PROCESS", 0):
        assert (flags & subprocess.DETACHED_PROCESS) == 0
    assert kwargs["stdin"] == subprocess.DEVNULL
