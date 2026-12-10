"""FastAPI server for the Personal Command Center."""

from __future__ import annotations

import pathlib
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from collector.config_loader import StudioConfig, load_studio_config
from collector.studio_scanner import scan_studio_work
from server.db import Database
from server.payload import build_bootstrap_payload

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB_DIR = PROJECT_ROOT / "web"
VALID_TRIAGE_TYPES = {"email", "drive", "event", "studio"}
VALID_BULK_TYPES = {"email", "drive", "event", "studio", "task", "deadline"}
VALID_BULK_ACTIONS = {"irrelevant", "restore", "done", "pin", "delete"}


class TriageUpdate(BaseModel):
    pinned: bool | None = None
    done: bool | None = None
    irrelevant: bool | None = None
    hidden: bool | None = None
    snoozed_until: str | None = None
    clear_snooze: bool = False
    note: str | None = None


class BulkItem(BaseModel):
    item_type: str
    item_id: str


class BulkActionRequest(BaseModel):
    action: str
    items: list[BulkItem] = Field(min_length=1, max_length=500)


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    subject_tag: str = "General"
    source_type: str = ""
    source_id: str = ""
    source_url: str = ""
    due_date: str = ""
    priority: str = "medium"
    est_minutes: int = Field(default=0, ge=0, le=480)
    scheduled_start: str = ""


class TaskUpdate(BaseModel):
    title: str | None = None
    subject_tag: str | None = None
    priority: str | None = None
    due_date: str | None = None
    est_minutes: int | None = Field(default=None, ge=0, le=480)
    scheduled_start: str | None = None
    completed: bool | None = None


class HabitCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    icon: str = "✓"


class RitualSave(BaseModel):
    kind: str
    intention: str = ""
    study_target_min: int = Field(default=120, ge=15, le=720)
    win_note: str = ""


class DeadlineCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    target_iso: str = Field(min_length=4)
    subject_tag: str = "General"
    kind: str = "exam"
    notes: str = ""


class FocusCreate(BaseModel):
    duration_min: int = Field(ge=1, le=240)
    subject_tag: str = "General"
    mode: str = "pomodoro"


def create_app(
    db: Database | None = None,
    config: StudioConfig | None = None,
) -> FastAPI:
    app = FastAPI(title="Personal Command Center", version="0.1.0")
    database = db or Database()
    studio_cfg = config or load_studio_config()
    studio_work_root = (studio_cfg.studio_root / "work").resolve()

    if WEB_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

    @app.middleware("http")
    async def add_no_cache_headers(request: Request, call_next: Any) -> Any:
        response = await call_next(request)
        path = request.url.path
        if path == "/" or path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
        return response

    @app.get("/", response_class=HTMLResponse)
    def serve_index() -> HTMLResponse:
        index_file = WEB_DIR / "index.html"
        if not index_file.exists():
            raise HTTPException(status_code=404, detail="Frontend not found")
        return HTMLResponse(index_file.read_text(encoding="utf-8"))

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "db": str(database.db_path)}

    @app.get("/api/bootstrap")
    def bootstrap() -> dict[str, Any]:
        return build_bootstrap_payload(database, config=studio_cfg)

    @app.post("/api/triage/{item_type}/{item_id:path}")
    def update_triage(item_type: str, item_id: str, body: TriageUpdate) -> dict[str, Any]:
        if item_type not in VALID_TRIAGE_TYPES:
            raise HTTPException(status_code=400, detail=f"Invalid item_type: {item_type}")
        return database.upsert_triage(
            item_type=item_type,
            item_id=item_id,
            pinned=int(body.pinned) if body.pinned is not None else None,
            done=int(body.done) if body.done is not None else None,
            irrelevant=int(body.irrelevant) if body.irrelevant is not None else None,
            hidden=int(body.hidden) if body.hidden is not None else None,
            snoozed_until=body.snoozed_until,
            clear_snooze=body.clear_snooze,
            note=body.note,
        )

    @app.post("/api/bulk")
    def bulk_action(body: BulkActionRequest) -> dict[str, Any]:
        if body.action not in VALID_BULK_ACTIONS:
            raise HTTPException(status_code=400, detail=f"Invalid action: {body.action}")
        for it in body.items:
            if it.item_type not in VALID_BULK_TYPES:
                raise HTTPException(status_code=400, detail=f"Invalid item_type: {it.item_type}")
        affected = database.bulk_action(
            [{"item_type": it.item_type, "item_id": it.item_id} for it in body.items],
            body.action,
        )
        return {"action": body.action, "affected": affected}

    @app.get("/api/tasks")
    def get_tasks() -> list[dict[str, Any]]:
        return database.list_tasks()

    @app.post("/api/tasks")
    def add_task(body: TaskCreate) -> dict[str, Any]:
        return database.create_task(
            title=body.title.strip(),
            subject_tag=body.subject_tag,
            source_type=body.source_type,
            source_id=body.source_id,
            source_url=body.source_url,
            due_date=body.due_date,
            priority=body.priority,
            est_minutes=body.est_minutes,
            scheduled_start=body.scheduled_start,
        )

    @app.patch("/api/tasks/{task_id}")
    def patch_task(task_id: int, body: TaskUpdate) -> dict[str, Any]:
        updated = database.update_task(task_id, body.model_dump())
        if not updated:
            raise HTTPException(status_code=404, detail="Task not found")
        return updated

    @app.delete("/api/tasks/{task_id}")
    def remove_task(task_id: int) -> dict[str, bool]:
        if not database.delete_task(task_id):
            raise HTTPException(status_code=404, detail="Task not found")
        return {"deleted": True}

    @app.get("/api/goals")
    def get_goals() -> list[dict[str, Any]]:
        return database.list_goals()

    @app.get("/api/goals/playbooks")
    def get_goal_playbooks() -> list[dict[str, str]]:
        from collector.goal_deriver import STUDY_PLAYBOOKS

        return STUDY_PLAYBOOKS

    @app.post("/api/goals")
    def add_goal(body: dict[str, Any]) -> dict[str, Any]:
        from collector.goal_deriver import build_playbook_tasks

        title = str(body.get("title") or "").strip()
        if not title:
            raise HTTPException(status_code=400, detail="Goal title is required")
        subject_tag = str(body.get("subject_tag") or "General")
        playbook = str(body.get("playbook") or "none").strip()
        custom_tasks = [str(t).strip() for t in (body.get("tasks") or []) if str(t).strip()]
        playbook_tasks = build_playbook_tasks(playbook, title, subject_tag) if playbook and playbook != "none" else []
        seen: set[str] = set()
        merged_tasks: list[str] = []
        for task_text in [*playbook_tasks, *custom_tasks]:
            low = task_text.lower()
            if low not in seen:
                seen.add(low)
                merged_tasks.append(task_text)
        return database.create_goal(
            title=title,
            subject_tag=subject_tag,
            target_iso=str(body.get("target_iso") or ""),
            tasks=merged_tasks,
        )

    @app.post("/api/goals/derive")
    def derive_goals() -> dict[str, Any]:
        from collector.goal_deriver import derive_goals_from_db

        counts = derive_goals_from_db(database)
        return {"derived": counts, "goals": database.list_goals()}

    @app.patch("/api/goals/{goal_id}")
    def patch_goal(goal_id: int, body: dict[str, Any]) -> dict[str, Any]:
        updated = database.update_goal(
            goal_id,
            title=body.get("title"),
            subject_tag=body.get("subject_tag"),
            target_iso=body.get("target_iso"),
            status=body.get("status"),
        )
        if not updated:
            raise HTTPException(status_code=404, detail="Goal not found")
        return updated

    @app.delete("/api/goals/{goal_id}")
    def remove_goal(goal_id: int) -> dict[str, bool]:
        database.delete_goal(goal_id)
        return {"deleted": True}

    @app.post("/api/goals/{goal_id}/tasks")
    def add_goal_task(goal_id: int, body: dict[str, Any]) -> dict[str, Any]:
        title = str(body.get("title") or "").strip()
        if not title:
            raise HTTPException(status_code=400, detail="Task title is required")
        created = database.add_goal_task(goal_id, title)
        if not created:
            raise HTTPException(status_code=404, detail="Goal not found")
        return created

    @app.patch("/api/goals/{goal_id}/tasks/{task_id}")
    def patch_goal_task(goal_id: int, task_id: int, body: dict[str, Any]) -> dict[str, Any]:
        updated = database.update_goal_task(
            goal_id,
            task_id,
            completed=body.get("completed"),
            title=body.get("title"),
        )
        if not updated:
            raise HTTPException(status_code=404, detail="Goal task not found")
        return updated

    @app.delete("/api/goals/{goal_id}/tasks/{task_id}")
    def remove_goal_task(goal_id: int, task_id: int) -> dict[str, bool]:
        database.delete_goal_task(goal_id, task_id)
        return {"deleted": True}

    @app.get("/api/deadlines")
    def get_deadlines() -> list[dict[str, Any]]:
        return database.list_deadlines()

    @app.post("/api/deadlines")
    def add_deadline(body: DeadlineCreate) -> dict[str, Any]:
        return database.create_deadline(
            title=body.title.strip(),
            target_iso=body.target_iso,
            subject_tag=body.subject_tag,
            kind=body.kind,
            notes=body.notes,
        )

    @app.delete("/api/deadlines/{deadline_id}")
    def remove_deadline(deadline_id: int) -> dict[str, bool]:
        if not database.delete_deadline(deadline_id):
            raise HTTPException(status_code=404, detail="Deadline not found")
        return {"deleted": True}

    @app.get("/api/focus")
    def get_focus() -> dict[str, Any]:
        return database.get_focus_stats()

    @app.post("/api/focus")
    def add_focus(body: FocusCreate) -> dict[str, Any]:
        session = database.log_focus_session(
            duration_min=body.duration_min,
            subject_tag=body.subject_tag,
            mode=body.mode,
        )
        stats = database.get_focus_stats()
        return {"session": session, "stats": stats}

    @app.post("/api/scan-local")
    def scan_local() -> dict[str, Any]:
        rows = scan_studio_work(studio_cfg)
        count = database.replace_studio_artifacts(rows)
        return {"count": count, "studio_artifacts": database.get_all_items()["studio_artifacts"]}

    @app.get("/api/local-file/{artifact_id}")
    def serve_local_file(artifact_id: str) -> FileResponse:
        artifact = database.get_artifact(artifact_id)
        if not artifact:
            raise HTTPException(status_code=404, detail="Artifact not found")
        target = pathlib.Path(artifact["file_path"]).resolve()
        if not studio_work_root.exists() or not target.is_relative_to(studio_work_root):
            raise HTTPException(status_code=403, detail="Access outside studio work directory denied")
        if not target.is_file():
            raise HTTPException(status_code=404, detail="File no longer exists on disk")
        media = "application/pdf" if target.suffix.lower() == ".pdf" else "text/plain; charset=utf-8"
        return FileResponse(path=str(target), media_type=media, filename=target.name)

    @app.get("/api/search")
    def search_all(q: str = Query(default="", min_length=1)) -> list[dict[str, Any]]:
        return database.search(q)

    @app.get("/api/habits")
    def get_habits() -> list[dict[str, Any]]:
        return database.list_habits()

    @app.post("/api/habits")
    def add_habit(body: HabitCreate) -> dict[str, Any]:
        return database.create_habit(name=body.name.strip(), icon=body.icon.strip() or "✓")

    @app.post("/api/habits/{habit_id}/toggle")
    def toggle_habit(habit_id: int) -> dict[str, Any]:
        updated = database.toggle_habit_today(habit_id)
        if not updated:
            raise HTTPException(status_code=404, detail="Habit not found")
        return updated

    @app.delete("/api/habits/{habit_id}")
    def remove_habit(habit_id: int) -> dict[str, bool]:
        if not database.delete_habit(habit_id):
            raise HTTPException(status_code=404, detail="Habit not found")
        return {"deleted": True}

    @app.get("/api/rituals/today")
    def get_rituals_today() -> dict[str, Any]:
        return database.get_today_rituals()

    @app.get("/api/rituals/history")
    def get_rituals_history(days: int = 14) -> dict[str, Any]:
        return {"items": database.list_ritual_history(days)}

    @app.post("/api/rituals")
    def save_daily_ritual(body: RitualSave) -> dict[str, Any]:
        if body.kind not in {"morning", "evening"}:
            raise HTTPException(status_code=400, detail="Invalid ritual kind")
        return database.save_ritual(
            kind=body.kind,
            intention=body.intention,
            study_target_min=body.study_target_min,
            win_note=body.win_note,
        )

    return app


app = create_app()
