"""Frameless native desktop shell for Personal Command Center via pywebview."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
import os
import pathlib
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from typing import Any

import uvicorn
import webview

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
APP_URL = "http://127.0.0.1:8787"
HEALTH_URL = f"{APP_URL}/api/health"
PROFILE_DIR = PROJECT_ROOT / "data" / "webview_profile"

MIN_WIDTH = 520
MIN_HEIGHT = 560
VALID_RESIZE_EDGES = {"n", "s", "e", "w", "ne", "nw", "se", "sw"}
VALID_PIP_ACTIONS = {"toggle", "reset", "mode", "close", "focus_main"}

PIP_WINDOW_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Focus Timer</title>
  <style>
    :root {
      --bg: #090b10;
      --surface: #11141c;
      --surface-2: #161b26;
      --border: #22293b;
      --text: #f1f5f9;
      --text-muted: #94a3b8;
      --accent: #6366f1;
      --accent-soft: rgba(99, 102, 241, 0.16);
      --green: #10b981;
      --green-soft: rgba(16, 185, 129, 0.14);
      --amber: #f59e0b;
      --amber-soft: rgba(245, 158, 11, 0.15);
      --font-sans: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --font-mono: "JetBrains Mono", ui-monospace, monospace;
      --pomo-num-font: var(--font-mono);
      --pomo-meta-font: var(--font-sans);
      --pomo-display-weight: 700;
      --pomo-display-tracking: -0.025em;
    }
    * { box-sizing: border-box; }
    html, body {
      margin: 0;
      padding: 0;
      height: 100%;
      background: var(--bg);
      color: var(--text);
      font-family: var(--font-sans);
      -webkit-font-smoothing: antialiased;
      overflow: hidden;
      user-select: none;
    }
    .pip-shell {
      height: 100%;
      background: var(--surface);
      border: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      padding: 8px 12px 12px;
      gap: 6px;
    }
    .pip-top {
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .pip-mode-toggle {
      display: inline-flex;
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 2px;
      gap: 2px;
      flex-shrink: 0;
    }
    .pip-mode-btn {
      border: none;
      background: transparent;
      color: var(--text-muted);
      font-size: 11px;
      font-weight: 600;
      padding: 3px 9px;
      border-radius: 6px;
      cursor: pointer;
      font-family: inherit;
    }
    .pip-mode-btn:hover { color: var(--text); }
    .pip-mode-btn.active[data-pip-mode="focus"] {
      background: var(--accent-soft);
      color: var(--accent);
    }
    .pip-mode-btn.active[data-pip-mode="break"] {
      background: var(--green-soft);
      color: var(--green);
    }
    .pip-drag {
      flex: 1;
      height: 24px;
      cursor: default;
    }
    .pip-close {
      width: 24px;
      height: 24px;
      border: 1px solid transparent;
      border-radius: 6px;
      background: transparent;
      color: var(--text-muted);
      font-size: 11px;
      cursor: pointer;
      display: grid;
      place-items: center;
      flex-shrink: 0;
    }
    .pip-close:hover {
      background: var(--surface-2);
      border-color: var(--border);
      color: var(--text);
    }
    .pip-center {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 6px;
    }
    .pip-badge {
      font-family: var(--pomo-meta-font);
      font-size: 11px;
      font-weight: 600;
      padding: 2px 10px;
      border-radius: 999px;
      background: var(--active-soft, var(--accent-soft));
      color: var(--active-color, var(--accent));
      max-width: 100%;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .pip-time {
      font-family: var(--pomo-num-font);
      font-variant-numeric: lining-nums tabular-nums;
      font-size: 36px;
      font-weight: var(--pomo-display-weight);
      letter-spacing: var(--pomo-display-tracking);
      line-height: 1.05;
    }
    .pip-track {
      width: 100%;
      height: 5px;
      border-radius: 999px;
      background: var(--surface-2);
      border: 1px solid var(--border);
      overflow: hidden;
    }
    .pip-fill {
      height: 100%;
      width: 0%;
      background: var(--active-color, var(--accent));
      transition: width 0.25s linear;
    }
    .pip-actions {
      display: flex;
      gap: 8px;
      width: 100%;
      justify-content: center;
    }
    .pip-btn {
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 5px 14px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      font-family: inherit;
    }
    .pip-btn.primary {
      background: var(--active-color, var(--accent));
      color: #fff;
      border-color: transparent;
    }
    .pip-btn.ghost {
      background: var(--surface-2);
      color: var(--text-muted);
    }
    .pip-btn:disabled { opacity: 0.45; cursor: not-allowed; }
  </style>
</head>
<body>
  <div class="pip-shell">
    <div class="pip-top">
      <div class="pip-mode-toggle" role="group" aria-label="Timer Mode">
        <button type="button" class="pip-mode-btn active" data-pip-mode="focus" id="pip-mode-focus">Focus</button>
        <button type="button" class="pip-mode-btn" data-pip-mode="break" id="pip-mode-break">Break</button>
      </div>
      <div class="pip-drag pywebview-drag-region" title="Drag floating timer"></div>
      <button type="button" class="pip-close" id="pip-close-btn" title="Close Floating Timer" aria-label="Close Floating Timer">✕</button>
    </div>
    <div class="pip-center">
      <div class="pip-badge" id="pip-badge">Focus</div>
      <div class="pip-time" id="pip-time">25:00</div>
      <div class="pip-track"><div class="pip-fill" id="pip-fill"></div></div>
    </div>
    <div class="pip-actions">
      <button type="button" class="pip-btn primary" id="pip-toggle-btn">Start</button>
      <button type="button" class="pip-btn ghost" id="pip-reset-btn">Reset</button>
    </div>
  </div>
  <script>
    window.__renderPip = function(payload) {
      if (!payload) return;
      const root = document.documentElement;
      const t = payload.tokens || {};
      const tokenMap = {
        "--bg": t.bg,
        "--surface": t.surface,
        "--surface-2": t.surface2,
        "--border": t.border,
        "--text": t.text,
        "--text-muted": t.textMuted,
        "--accent": t.accent,
        "--accent-soft": t.accentSoft,
        "--green": t.green,
        "--green-soft": t.greenSoft,
        "--amber": t.amber,
        "--amber-soft": t.amberSoft,
        "--font-sans": t.fontSans,
        "--font-mono": t.fontMono,
        "--pomo-num-font": t.pomoNumFont,
        "--pomo-meta-font": t.pomoMetaFont,
        "--pomo-display-weight": t.pomoDisplayWeight,
        "--pomo-display-tracking": t.pomoDisplayTracking
      };
      for (const [k, v] of Object.entries(tokenMap)) {
        if (v) root.style.setProperty(k, String(v));
      }
      const isBreak = payload.mode === "break";
      const isPaused = payload.phase === "paused";
      const activeColor = isPaused ? (t.amber || "#f59e0b") : isBreak ? (t.green || "#10b981") : (t.accent || "#6366f1");
      const activeSoft = isPaused ? (t.amberSoft || "rgba(245,158,11,0.15)") : isBreak ? (t.greenSoft || "rgba(16,185,129,0.14)") : (t.accentSoft || "rgba(99,102,241,0.16)");
      root.style.setProperty("--active-color", activeColor);
      root.style.setProperty("--active-soft", activeSoft);

      const fBtn = document.getElementById("pip-mode-focus");
      const bBtn = document.getElementById("pip-mode-break");
      if (fBtn) fBtn.classList.toggle("active", !isBreak);
      if (bBtn) bBtn.classList.toggle("active", isBreak);

      const badge = document.getElementById("pip-badge");
      if (badge) {
        const subj = payload.subject || "General";
        const label = isPaused ? "Paused" : isBreak ? "Break" : "Focus";
        badge.textContent = isBreak ? label : `${label} · ${subj}`;
      }
      const timeEl = document.getElementById("pip-time");
      if (timeEl && payload.timeText) timeEl.textContent = payload.timeText;
      const fillEl = document.getElementById("pip-fill");
      if (fillEl) fillEl.style.width = `${Math.max(0, Math.min(100, Number(payload.pct) || 0)).toFixed(2)}%`;

      const toggleBtn = document.getElementById("pip-toggle-btn");
      if (toggleBtn) toggleBtn.textContent = payload.phase === "running" ? "Pause" : payload.phase === "paused" ? "Resume" : "Start";
      const resetBtn = document.getElementById("pip-reset-btn");
      if (resetBtn) resetBtn.disabled = payload.phase === "idle";
    };

    function sendPipAction(action, value) {
      try {
        window.pywebview?.api?.pip_action(action, value || "");
      } catch {}
    }

    document.getElementById("pip-mode-focus")?.addEventListener("click", () => sendPipAction("mode", "focus"));
    document.getElementById("pip-mode-break")?.addEventListener("click", () => sendPipAction("mode", "break"));
    document.getElementById("pip-toggle-btn")?.addEventListener("click", () => sendPipAction("toggle", ""));
    document.getElementById("pip-reset-btn")?.addEventListener("click", () => sendPipAction("reset", ""));
    document.getElementById("pip-close-btn")?.addEventListener("click", () => sendPipAction("close", ""));
  </script>
</body>
</html>
"""


def compute_resized_rect(
    start_rect: tuple[int, int, int, int],
    edge: str,
    dx: int,
    dy: int,
    min_w: int,
    min_h: int,
) -> tuple[int, int, int, int]:
    """Compute clamped (x, y, width, height) from initial (left, top, right, bottom) and cursor delta."""
    left, top, right, bottom = start_rect
    if "e" in edge:
        right = max(left + min_w, right + dx)
    if "w" in edge:
        left = min(right - min_w, left + dx)
    if "s" in edge:
        bottom = max(top + min_h, bottom + dy)
    if "n" in edge:
        top = min(bottom - min_h, top + dy)
    return left, top, right - left, bottom - top


def _is_server_ready(timeout: float = 0.8) -> bool:
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def _ensure_server() -> None:
    if _is_server_ready():
        return
    thread = threading.Thread(
        target=uvicorn.run,
        args=("server.app:app",),
        kwargs={"host": "127.0.0.1", "port": 8787, "log_level": "warning"},
        daemon=True,
    )
    thread.start()
    deadline = time.monotonic() + 8.0
    while time.monotonic() < deadline:
        if _is_server_ready(timeout=0.5):
            return
        time.sleep(0.25)


class PipWindowApi:
    """JS-to-Python bridge inside the always-on-top floating timer window."""

    def __init__(self, parent: "DesktopWindowApi") -> None:
        self._parent = parent

    def pip_action(self, action: str, value: str = "") -> bool:
        if action not in VALID_PIP_ACTIONS:
            return False
        if action == "close":
            return self._parent.close_pip()
        if action == "focus_main":
            if self._parent._window is not None:
                try:
                    self._parent._window.restore()
                except Exception:
                    pass
            return True
        js = (
            "window.__handlePipAction && "
            f"window.__handlePipAction({json.dumps(action)}, {json.dumps(str(value or ''))})"
        )
        self._parent._eval_main(js)
        return True


class DesktopWindowApi:
    """JS-to-Python bridge for frameless window controls, resize, PiP, and external links."""

    def __init__(self) -> None:
        self._window: Any = None
        self._maximized = False
        self._resizing = False
        self._pip_window: Any = None
        self._pip_state: dict[str, Any] = {}

    def bind(self, window: Any) -> None:
        self._window = window

    def _eval_main(self, js: str) -> None:
        if self._window is None:
            return
        try:
            self._window.evaluate_js(js)
        except Exception:
            pass

    def _eval_pip(self, js: str) -> None:
        if self._pip_window is None:
            return
        try:
            self._pip_window.evaluate_js(js)
        except Exception:
            pass

    def _get_hwnd_and_scale(self) -> tuple[int, float] | None:
        if self._window is None:
            return None
        try:
            from webview.platforms.winforms import BrowserView

            form = BrowserView.instances.get(self._window.uid)
            if form is None:
                return None
            hwnd = int(form.Handle.ToInt32())
            scale = float(getattr(form, "_scale", 1.0) or 1.0)
            return hwnd, scale
        except Exception:
            return None

    def minimize(self) -> None:
        if self._window is not None:
            self._window.minimize()

    def toggle_maximize(self) -> bool:
        if self._window is None:
            return self._maximized
        if self._maximized:
            self._window.restore()
            self._maximized = False
        else:
            self._window.maximize()
            self._maximized = True
        return self._maximized

    def close(self) -> None:
        self.close_pip()
        if self._window is not None:
            self._window.destroy()

    def is_pip_open(self) -> bool:
        return self._pip_window is not None

    def open_pip(self, initial_state: dict[str, Any] | None = None) -> bool:
        if isinstance(initial_state, dict):
            self._pip_state = initial_state
        if self._pip_window is not None:
            self.update_pip(self._pip_state)
            return True

        bg_color = "#090b10"
        tokens = self._pip_state.get("tokens") if isinstance(self._pip_state, dict) else None
        if isinstance(tokens, dict) and isinstance(tokens.get("bg"), str) and tokens["bg"]:
            bg_color = tokens["bg"]

        pip_win = webview.create_window(
            "Focus Timer",
            html=PIP_WINDOW_HTML,
            js_api=PipWindowApi(self),
            width=310,
            height=198,
            frameless=True,
            easy_drag=False,
            resizable=False,
            on_top=True,
            background_color=bg_color,
        )
        self._pip_window = pip_win

        def _on_loaded() -> None:
            if self._pip_state:
                self._eval_pip(f"window.__renderPip && window.__renderPip({json.dumps(self._pip_state)})")

        def _on_closed() -> None:
            self._pip_window = None
            self._eval_main("window.__onDesktopPipClosed && window.__onDesktopPipClosed()")

        pip_win.events.loaded += _on_loaded
        pip_win.events.closed += _on_closed
        return True

    def update_pip(self, state_dict: dict[str, Any]) -> bool:
        if isinstance(state_dict, dict):
            self._pip_state = state_dict
        if self._pip_window is None:
            return False
        self._eval_pip(f"window.__renderPip && window.__renderPip({json.dumps(self._pip_state)})")
        return True

    def close_pip(self) -> bool:
        win = self._pip_window
        self._pip_window = None
        if win is not None:
            try:
                win.destroy()
            except Exception:
                pass
        return True

    def start_resize(self, edge: str) -> bool:
        if edge not in VALID_RESIZE_EDGES or self._maximized or self._resizing:
            return False
        info = self._get_hwnd_and_scale()
        if not info:
            return False

        hwnd, scale = info
        user32 = ctypes.windll.user32
        start_pt = wintypes.POINT()
        start_rc = wintypes.RECT()
        if not user32.GetCursorPos(ctypes.byref(start_pt)):
            return False
        if not user32.GetWindowRect(hwnd, ctypes.byref(start_rc)):
            return False

        start_rect = (start_rc.left, start_rc.top, start_rc.right, start_rc.bottom)
        start_x, start_y = start_pt.x, start_pt.y
        min_w = int(MIN_WIDTH * scale)
        min_h = int(MIN_HEIGHT * scale)

        self._resizing = True

        def _resize_loop() -> None:
            SWP_NOZORDER = 0x0004
            SWP_NOACTIVATE = 0x0010
            VK_LBUTTON = 0x01
            last_geom = (
                start_rect[0],
                start_rect[1],
                start_rect[2] - start_rect[0],
                start_rect[3] - start_rect[1],
            )
            cur_pt = wintypes.POINT()
            try:
                while (user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000) != 0:
                    if user32.GetCursorPos(ctypes.byref(cur_pt)):
                        dx = cur_pt.x - start_x
                        dy = cur_pt.y - start_y
                        geom = compute_resized_rect(start_rect, edge, dx, dy, min_w, min_h)
                        if geom != last_geom:
                            user32.SetWindowPos(
                                hwnd,
                                0,
                                geom[0],
                                geom[1],
                                geom[2],
                                geom[3],
                                SWP_NOZORDER | SWP_NOACTIVATE,
                            )
                            last_geom = geom
                    time.sleep(0.008)
            finally:
                self._resizing = False

        threading.Thread(target=_resize_loop, daemon=True).start()
        return True

    def open_external(self, url: str) -> bool:
        target = str(url or "").strip()
        if not target.startswith(("http://", "https://")):
            return False
        webbrowser.open(target)
        return True


def _trigger_background_push() -> None:
    """Spawn a detached hidden background push when the desktop window closes."""
    if os.environ.get("COMMAND_CENTER_DISABLE_AUTO_SYNC") == "1":
        return
    python_exe = PROJECT_ROOT / ".venv" / "Scripts" / "pythonw.exe"
    if not python_exe.exists():
        python_exe = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
    if not python_exe.exists():
        python_exe = pathlib.Path(sys.executable)
    sync_script = PROJECT_ROOT / "collector" / "sync.py"
    if not sync_script.exists():
        return
    log_path = PROJECT_ROOT / "data" / "autosync.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    startupinfo = None
    if hasattr(subprocess, "STARTUPINFO"):
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", 0)
        startupinfo.wShowWindow = getattr(subprocess, "SW_HIDE", 0)
    try:
        with log_path.open("a", encoding="utf-8") as log_fh:
            subprocess.Popen(
                [str(python_exe), str(sync_script), "--push-state", "--only-if-changed"],
                cwd=str(PROJECT_ROOT),
                stdin=subprocess.DEVNULL,
                stdout=log_fh,
                stderr=log_fh,
                creationflags=flags,
                startupinfo=startupinfo,
                close_fds=True,
            )
    except Exception:
        pass


def main() -> None:
    _ensure_server()
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    api = DesktopWindowApi()
    window = webview.create_window(
        "Command Center",
        url=APP_URL,
        js_api=api,
        width=1240,
        height=820,
        min_size=(MIN_WIDTH, MIN_HEIGHT),
        frameless=True,
        easy_drag=False,
        resizable=True,
        background_color="#090b10",
    )
    api.bind(window)
    window.events.closed += lambda: api.close_pip()
    webview.start(
        gui="edgechromium",
        private_mode=False,
        storage_path=str(PROFILE_DIR),
    )
    _trigger_background_push()


if __name__ == "__main__":
    main()
