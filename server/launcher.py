"""Silent GUI-subsystem launcher for Personal Command Center (zero console flash)."""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import pathlib
import subprocess
import sys
import time
import traceback
import urllib.request
import webbrowser
from zoneinfo import ZoneInfo

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
HEALTH_URL = "http://127.0.0.1:8787/api/health"
APP_URL = "http://127.0.0.1:8787"
MANILA_TZ = ZoneInfo("Asia/Manila")
BROWSER_CANDIDATES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)


def _no_window_flags(*, new_group: bool = False) -> int:
    """Return Windows creation flags that suppress console windows without DETACHED_PROCESS."""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    if new_group:
        flags |= getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    return flags


def _hidden_startupinfo() -> subprocess.STARTUPINFO | None:
    """Return a STARTUPINFO configured to hide any child window on Windows."""
    if not hasattr(subprocess, "STARTUPINFO"):
        return None
    si = subprocess.STARTUPINFO()
    si.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", 0)
    si.wShowWindow = getattr(subprocess, "SW_HIDE", 0)
    return si


def _resolve_executables(project_root: pathlib.Path = PROJECT_ROOT) -> tuple[pathlib.Path, pathlib.Path]:
    """Resolve (python.exe, pythonw.exe) from .venv/Scripts, falling back to sys.executable."""
    scripts_dir = project_root / ".venv" / "Scripts"
    python_exe = scripts_dir / "python.exe"
    if not python_exe.exists():
        python_exe = pathlib.Path(sys.executable)
    pythonw_exe = scripts_dir / "pythonw.exe"
    if not pythonw_exe.exists():
        pythonw_exe = python_exe
    return python_exe, pythonw_exe


def _append_autosync_log(project_root: pathlib.Path, message: str) -> None:
    log_path = project_root / "data" / "autosync.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.now(MANILA_TZ).isoformat()
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(f"[{ts}] {message}\n")


def is_server_ready(timeout: float = 2.0) -> bool:
    """Return True if the local FastAPI health endpoint responds with status == 'ok'."""
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=timeout) as resp:
            if resp.status != 200:
                return False
            data = json.loads(resp.read().decode("utf-8"))
            return isinstance(data, dict) and data.get("status") == "ok"
    except Exception:
        return False


def run_auto_sync(project_root: pathlib.Path = PROJECT_ROOT) -> None:
    """Run sync_pc.ps1 -Mode Pull silently if present, logging output to data/autosync.log."""
    sync_script = project_root / "scripts" / "sync_pc.ps1"
    if not sync_script.exists():
        return
    log_path = project_root / "data" / "autosync.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with log_path.open("a", encoding="utf-8") as log_fh:
            subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(sync_script),
                    "-Mode",
                    "Pull",
                    "-NoStopServer",
                    "-SkipProfile",
                ],
                cwd=str(project_root),
                stdin=subprocess.DEVNULL,
                stdout=log_fh,
                stderr=subprocess.STDOUT,
                creationflags=_no_window_flags(),
                startupinfo=_hidden_startupinfo(),
                check=False,
            )
    except Exception as exc:
        _append_autosync_log(project_root, f"Auto-pull skipped/failed: {exc}")


def start_server(project_root: pathlib.Path = PROJECT_ROOT) -> None:
    """Start hidden uvicorn server and wait up to 10s for /api/health to respond."""
    data_dir = project_root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    out_log = data_dir / "server.out.log"
    err_log = data_dir / "server.err.log"
    _, pythonw_exe = _resolve_executables(project_root)

    with out_log.open("wb") as out_fh, err_log.open("wb") as err_fh:
        subprocess.Popen(
            [
                str(pythonw_exe),
                "-m",
                "uvicorn",
                "server.app:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8787",
                "--no-use-colors",
            ],
            cwd=str(project_root),
            stdin=subprocess.DEVNULL,
            stdout=out_fh,
            stderr=err_fh,
            creationflags=_no_window_flags(new_group=True),
            startupinfo=_hidden_startupinfo(),
            close_fds=True,
        )

    for _ in range(25):
        time.sleep(0.4)
        if is_server_ready(timeout=2.0):
            return


def can_use_desktop_shell() -> bool:
    """Check in-process whether pywebview is importable without spawning a console."""
    return importlib.util.find_spec("webview") is not None


def launch_client(*, browser: bool = False, project_root: pathlib.Path = PROJECT_ROOT) -> None:
    """Open the pywebview desktop shell or fall back to browser app mode."""
    if not browser and can_use_desktop_shell():
        _, pythonw_exe = _resolve_executables(project_root)
        subprocess.Popen(
            [str(pythonw_exe), "-m", "server.desktop_shell"],
            cwd=str(project_root),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=_no_window_flags(new_group=True),
            startupinfo=_hidden_startupinfo(),
            close_fds=True,
        )
        return

    for candidate in BROWSER_CANDIDATES:
        if pathlib.Path(candidate).exists():
            subprocess.Popen(
                [candidate, f"--app={APP_URL}"],
                cwd=str(project_root),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
            )
            return
    webbrowser.open(APP_URL)


def launch(
    *,
    browser: bool = False,
    skip_auto_sync: bool = False,
    project_root: pathlib.Path = PROJECT_ROOT,
) -> int:
    """Ensure server is running (with optional auto-sync) and launch the Command Center UI."""
    (project_root / "data").mkdir(parents=True, exist_ok=True)
    if not is_server_ready():
        if not skip_auto_sync:
            run_auto_sync(project_root)
        start_server(project_root)
    launch_client(browser=browser, project_root=project_root)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Silent launcher for Personal Command Center.")
    parser.add_argument("--browser", action="store_true", help="Open in browser app mode instead of pywebview.")
    parser.add_argument("--skip-auto-sync", action="store_true", help="Skip startup Drive/Git pull.")
    args = parser.parse_args(argv)
    try:
        return launch(browser=args.browser, skip_auto_sync=args.skip_auto_sync)
    except Exception:
        _append_autosync_log(PROJECT_ROOT, f"Launcher failed:\n{traceback.format_exc()}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
