from __future__ import annotations

import asyncio
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
import os
from pathlib import Path
import sys
import uuid
from typing import Any

from modules.db import IPTVDatabase


ALLOWED_COMMANDS = {
    "fetch",
    "format",
    "generate",
    "generate_unused",
    "playback",
    "diff",
    "check",
    "all",
    "auto",
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_cli_args(
    command: str,
    params: dict[str, Any] | None = None,
) -> list[str]:
    if command not in ALLOWED_COMMANDS:
        raise ValueError(f"Unsupported command: {command}")

    params = params or {}
    args = [command]

    if command == "generate":
        if params.get("all_profiles"):
            args.append("--all-profiles")
        elif params.get("profile"):
            args.extend(["--profile", str(params["profile"]).strip()])
        else:
            mode = str(params.get("mode", "private")).strip()
            if mode not in {"private", "public"}:
                raise ValueError("mode must be 'private' or 'public'")
            area = str(params.get("area", "")).strip()
            if not area:
                raise ValueError("area is required for generate")
            filter_flag = bool(params.get("filter", True))
            args.extend(["--mode", mode, "--area", area])
            if filter_flag:
                args.extend(["--filter", "true"])
    elif command == "generate_unused":
        area = str(params.get("area", "")).strip()
        if not area:
            raise ValueError("area is required for generate_unused")
        args.extend(["--area", area])

    return args


@dataclass
class TaskRecord:
    id: str
    command: str
    args: list[str]
    status: str = "running"
    created_at: str = field(default_factory=utc_now_iso)
    finished_at: str | None = None
    exit_code: int | None = None
    progress: dict[str, Any] | None = None
    logs: list[str] = field(default_factory=list)
    _seq: int = field(default=0, repr=False)
    _subscribers: list[asyncio.Queue[dict[str, Any]]] = field(
        default_factory=list, repr=False
    )
    _process: asyncio.subprocess.Process | None = field(default=None, repr=False)

    def summary(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "command": self.command,
            "args": self.args,
            "status": self.status,
            "created_at": self.created_at,
            "finished_at": self.finished_at,
            "exit_code": self.exit_code,
            "progress": self.progress,
            "log_count": len(self.logs),
        }

    def detail(self) -> dict[str, Any]:
        data = self.summary()
        data["logs"] = list(self.logs)
        return data

    def publish(self, event: dict[str, Any]) -> None:
        for queue in list(self._subscribers):
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                pass


class TaskManager:
    """Runs iptvTool CLI commands as subprocesses and streams live logs."""

    def __init__(
        self,
        project_dir: str | Path,
        python_executable: str | None = None,
        max_history: int = 30,
        max_log_lines: int = 5000,
        db: IPTVDatabase | None = None,
    ) -> None:
        self.project_dir = Path(project_dir)
        self.python_executable = python_executable or sys.executable
        self.max_history = max_history
        self.max_log_lines = max_log_lines
        self.db = db
        self._tasks: dict[str, TaskRecord] = {}
        self._order: deque[str] = deque()
        self._active_task_id: str | None = None
        self._lock = asyncio.Lock()

    @property
    def active_task(self) -> TaskRecord | None:
        if not self._active_task_id:
            return None
        task = self._tasks.get(self._active_task_id)
        if task and task.status == "running":
            return task
        return None

    def list_tasks(self) -> list[dict[str, Any]]:
        if self.db is not None:
            return self.db.list_task_runs(limit=self.max_history)
        return [
            self._tasks[task_id].summary()
            for task_id in reversed(self._order)
            if task_id in self._tasks
        ]

    def get_task(self, task_id: str) -> TaskRecord | None:
        return self._tasks.get(task_id)

    def get_task_detail(self, task_id: str) -> dict[str, Any] | None:
        record = self._tasks.get(task_id)
        if record is not None:
            return record.detail()
        if self.db is not None:
            return self.db.get_task_run(task_id)
        return None

    def _persist_record(self, record: TaskRecord) -> None:
        if self.db is None:
            return
        self.db.save_task_run(
            task_id=record.id,
            command=record.command,
            args=record.args,
            status=record.status,
            created_at=record.created_at,
            finished_at=record.finished_at,
            exit_code=record.exit_code,
            logs=record.logs,
        )

    async def start_task(
        self,
        command: str,
        params: dict[str, Any] | None = None,
    ) -> TaskRecord:
        cli_args = build_cli_args(command, params)

        async with self._lock:
            if self.active_task is not None:
                raise RuntimeError(
                    f"Another task ({self.active_task.command}) is already running."
                )

            task_id = uuid.uuid4().hex[:12]
            record = TaskRecord(id=task_id, command=command, args=cli_args)
            self._tasks[task_id] = record
            self._order.append(task_id)
            self._active_task_id = task_id

            while len(self._order) > self.max_history:
                oldest_id = self._order.popleft()
                if oldest_id != self._active_task_id:
                    self._tasks.pop(oldest_id, None)

            full_cmd = [
                self.python_executable,
                "-u",
                str(self.project_dir / "main.py"),
                *cli_args,
            ]
            env = os.environ.copy()
            env["PYTHONUNBUFFERED"] = "1"
            env["IPTV_WEB_PROGRESS"] = "1"

            process = await asyncio.create_subprocess_exec(
                *full_cmd,
                cwd=str(self.project_dir),
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
            record._process = process
            self._persist_record(record)
            asyncio.create_task(self._monitor_task(record))
            return record

    async def cancel_task(self, task_id: str) -> TaskRecord:
        record = self._tasks.get(task_id)
        if record is None:
            raise KeyError(f"Task not found: {task_id}")
        if record.status != "running" or record._process is None:
            return record

        record.status = "cancelled"
        self._append_log(record, "[WebUI] Stopping task...")
        try:
            record._process.terminate()
            try:
                await asyncio.wait_for(record._process.wait(), timeout=3.0)
            except asyncio.TimeoutError:
                record._process.kill()
                await record._process.wait()
        except ProcessLookupError:
            pass
        return record

    def subscribe(
        self, task_id: str
    ) -> tuple[TaskRecord, asyncio.Queue[dict[str, Any]]]:
        record = self._tasks.get(task_id)
        if record is None:
            raise KeyError(f"Task not found: {task_id}")
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=1000)
        record._subscribers.append(queue)
        return record, queue

    def unsubscribe(
        self, record: TaskRecord, queue: asyncio.Queue[dict[str, Any]]
    ) -> None:
        if queue in record._subscribers:
            record._subscribers.remove(queue)

    def _append_log(self, record: TaskRecord, line: str) -> None:
        if len(record.logs) >= self.max_log_lines:
            record.logs.pop(0)
        record._seq += 1
        record.logs.append(line)
        record.publish({"type": "log", "seq": record._seq, "line": line})

    @staticmethod
    def _parse_progress_line(line: str) -> dict[str, Any] | None:
        prefix = "@@PROGRESS@@ "
        if not line.startswith(prefix):
            return None
        rest = line[len(prefix) :].strip()
        parts = rest.split(" ", 1)
        if not parts or "/" not in parts[0]:
            return None
        try:
            current_s, total_s = parts[0].split("/", 1)
            current = int(current_s)
            total = int(total_s)
        except ValueError:
            return None
        percent = int(round((current / total) * 100)) if total > 0 else 0
        percent = max(0, min(100, percent))
        label = parts[1].strip() if len(parts) > 1 else ""
        return {
            "current": current,
            "total": total,
            "percent": percent,
            "label": label,
        }

    async def _monitor_task(self, record: TaskRecord) -> None:
        process = record._process
        assert process is not None
        try:
            if process.stdout is not None:
                while True:
                    raw = await process.stdout.readline()
                    if not raw:
                        break
                    text = raw.decode("utf-8", errors="replace").rstrip("\r\n")
                    progress = self._parse_progress_line(text)
                    if progress is not None:
                        record.progress = progress
                        record.publish({"type": "progress", "progress": progress})
                        continue
                    self._append_log(record, text)
            exit_code = await process.wait()
            record.exit_code = exit_code
            if record.status != "cancelled":
                record.status = "success" if exit_code == 0 else "failed"
        except Exception as exc:
            self._append_log(record, f"[WebUI] Task error: {exc}")
            record.status = "failed"
            record.exit_code = -1
        finally:
            record.finished_at = utc_now_iso()
            record._process = None
            if self._active_task_id == record.id:
                self._active_task_id = None
            self._persist_record(record)
            record.publish({"type": "done", "task": record.summary()})
