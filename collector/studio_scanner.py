"""Read-only scanner for local lcup-med-studio outputs, digests, and missing books."""

from __future__ import annotations

import hashlib
import pathlib
import re
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from collector.classifier import match_subject
from collector.config_loader import StudioConfig

MANILA_TZ = ZoneInfo("Asia/Manila")
DRIVE_URL_RE = re.compile(r"https://drive\.google\.com/[^\s\)\]]+")

# Skip huge raw textbooks, temp/QA artifacts, and caches
EXCLUDED_DIR_PARTS = {
    "_all_past_exams_dl",
    "_drive_file_cache",
    "_ocr_cache",
    "_reap_index",
    "_samplex_bank",
    "book_cache",
    "book_index",
    "qa",
    "qa_trans",
    "crops",
    "__pycache__",
}


def _artifact_id(path_str: str) -> str:
    return hashlib.sha1(path_str.lower().encode("utf-8")).hexdigest()[:16]


def _human_mtime(path: pathlib.Path) -> str:
    ts = path.stat().st_mtime
    return datetime.fromtimestamp(ts, MANILA_TZ).isoformat()


def scan_studio_work(config: StudioConfig) -> list[dict[str, Any]]:
    """Index daily digests, deliverable PDFs, and missing_books.md from lcup-med-studio."""
    work_dir = config.studio_root / "work"
    if not work_dir.exists():
        return []

    artifacts: list[dict[str, Any]] = []

    # 1. Daily digests
    digests_dir = work_dir / "daily_digests"
    if digests_dir.exists():
        for md_path in sorted(digests_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)[:20]:
            text = md_path.read_text(encoding="utf-8", errors="replace")
            urls = DRIVE_URL_RE.findall(text)
            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            summary = " | ".join(lines[:4])[:280]
            subj = match_subject(f"{md_path.name} {text[:400]}", config.subjects, fallback_subject="General")
            artifacts.append(
                {
                    "id": _artifact_id(str(md_path.resolve())),
                    "kind": "Daily Digest",
                    "title": md_path.stem.replace("_", " "),
                    "subject_tag": subj,
                    "file_path": str(md_path.resolve()),
                    "drive_url": urls[0] if urls else "",
                    "modified_time": _human_mtime(md_path),
                    "summary_text": summary,
                }
            )

    # 2. Missing books alert
    missing_books = work_dir / "missing_books.md"
    if missing_books.exists():
        text = missing_books.read_text(encoding="utf-8", errors="replace")
        missing_count = text.lower().count("[missing]") + text.lower().count("- [ ]")
        lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
        artifacts.append(
            {
                "id": _artifact_id(str(missing_books.resolve())),
                "kind": "Books Tracker",
                "title": "Missing Reference Books Tracker",
                "subject_tag": "General",
                "file_path": str(missing_books.resolve()),
                "drive_url": "",
                "modified_time": _human_mtime(missing_books),
                "summary_text": f"{missing_count} tracked entries — " + " ".join(lines[:2])[:220],
            }
        )

    # 3. Deliverable PDFs inside work/ (runs, *_le*, *tutorial*)
    pdf_candidates: list[pathlib.Path] = []
    for pdf in work_dir.rglob("*.pdf"):
        rel_parts = set(pdf.relative_to(work_dir).parts[:-1])
        if rel_parts & EXCLUDED_DIR_PARTS:
            continue
        low_name = pdf.name.lower()
        if any(skip in low_name for skip in ("_raw", "_tmp", "debug", "crop", "verify")):
            continue
        pdf_candidates.append(pdf)

    pdf_candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    for pdf in pdf_candidates[:60]:
        rel = pdf.relative_to(work_dir)
        parent_hint = " ".join(rel.parts[:-1])
        subj = match_subject(f"{pdf.name} {parent_hint}", config.subjects, fallback_subject="General")
        low = f"{pdf.name} {parent_hint}".lower()
        if "sgd" in low:
            kind = "SGD Simulator"
        elif "rapid" in low or "qbank" in low or "samplex" in low or "exam" in low:
            kind = "Exam Prep PDF"
        else:
            kind = "Study Trans PDF"
        size_mb = round(pdf.stat().st_size / (1024 * 1024), 2)
        artifacts.append(
            {
                "id": _artifact_id(str(pdf.resolve())),
                "kind": kind,
                "title": pdf.stem.replace("_", " "),
                "subject_tag": subj,
                "file_path": str(pdf.resolve()),
                "drive_url": "",
                "modified_time": _human_mtime(pdf),
                "summary_text": f"{rel.parent} ({size_mb} MB)",
            }
        )

    return artifacts
