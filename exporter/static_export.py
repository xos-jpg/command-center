"""Export a self-contained single-file HTML snapshot for offline/mobile viewing."""

from __future__ import annotations

import json
import pathlib
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from collector.config_loader import StudioConfig
from server.db import Database
from server.payload import build_bootstrap_payload

MANILA_TZ = ZoneInfo("Asia/Manila")
PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_EXPORT_PATH = PROJECT_ROOT / "exports" / "command_center_snapshot.html"
DEFAULT_META_PATH = PROJECT_ROOT / "exports" / "snapshot_meta.json"


def _safe_json_for_script(obj: Any) -> str:
    """Serialize JSON safely for inline <script> without allowing </script> breakout."""
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def export_snapshot(
    db: Database,
    config: StudioConfig | None = None,
    output_path: pathlib.Path | str = DEFAULT_EXPORT_PATH,
    web_dir: pathlib.Path | str | None = None,
    meta_path: pathlib.Path | str = DEFAULT_META_PATH,
) -> pathlib.Path:
    out = pathlib.Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    wdir = pathlib.Path(web_dir) if web_dir else (PROJECT_ROOT / "web")

    index_html = (wdir / "index.html").read_text(encoding="utf-8")
    styles_css = (wdir / "styles.css").read_text(encoding="utf-8")
    app_js = (wdir / "app.js").read_text(encoding="utf-8")

    payload = build_bootstrap_payload(db, config=config, snapshot_meta_path=pathlib.Path(meta_path))
    payload["meta"]["is_static_snapshot"] = True
    snapshot_script = f"<script>window.__STATIC_SNAPSHOT__ = {_safe_json_for_script(payload)};</script>"

    # Replace external CSS/JS links with inline equivalents
    bundled = index_html.replace(
        '<link rel="stylesheet" href="/static/styles.css" />',
        f"<style>\n{styles_css}\n</style>",
    )
    bundled = bundled.replace(
        '<script src="/static/app.js" defer></script>',
        f"{snapshot_script}\n<script>\n{app_js}\n</script>",
    )

    out.write_text(bundled, encoding="utf-8")
    return out


def save_snapshot_meta(
    drive_url: str = "",
    file_id: str = "",
    meta_path: pathlib.Path | str = DEFAULT_META_PATH,
) -> None:
    mp = pathlib.Path(meta_path)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(
        json.dumps(
            {
                "exported_at": datetime.now(MANILA_TZ).isoformat(),
                "drive_url": drive_url,
                "file_id": file_id,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
