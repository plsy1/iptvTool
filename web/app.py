from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from modules.config import Config
from modules.db import get_database
from modules.generator import M3UPlaylistGenerator
from modules.group_rules import GroupRuleEngine, default_group_rules_from_config
from modules.tvg_rules import TvgNameRuleEngine, default_rules_from_config
from web.tasks import TaskManager


class RunTaskRequest(BaseModel):
    command: str
    params: dict[str, Any] = Field(default_factory=dict)


class UpdateConfigRequest(BaseModel):
    data: dict[str, Any]


class SortRuleItem(BaseModel):
    group_name: str = ""
    channel_name: str


class UpdateSortRulesRequest(BaseModel):
    rules: list[SortRuleItem]


class UpdateTvgRulesRequest(BaseModel):
    rules_text: str


class PreviewTvgRulesRequest(BaseModel):
    rules_text: str
    sample_name: str = ""
    sample_id: str = ""


class M3UProfileRequest(BaseModel):
    original_name: str | None = None
    name: str
    description: str = ""
    stream_type: str = "unicast"
    area: str = "taian"
    output_filename: str = ""
    udpxy_base_url: str = ""
    live_rtsp_prefix: str = ""
    catchup_rtsp_prefix: str = ""
    player_format: str = "aptv"
    enable_catchup: bool = True
    keep_unicast_query: bool = False
    exclude_ids: list[str] = Field(default_factory=list)
    enabled: bool = True


class ChannelChangeRequest(BaseModel):
    change_date: str
    summary: str


CONFIG_FILES: dict[str, dict[str, str]] = {
    "scraper": {
        "filename": "scraper_config.json",
        "title": "IPTV 账号与鉴权",
        "description": "机顶盒登录、EAS 服务器及加密密钥",
    },
    "generator": {
        "filename": "generator_config.json",
        "title": "M3U 全局默认",
        "description": "默认 EPG、台标前缀与组播代理模板",
    },
    "postprocessor": {
        "filename": "postprocessor_config.json",
        "title": "回看与后处理",
        "description": "回看探测并发数、偏移时间与候选回看节点",
    },
    "formatter": {
        "filename": "formatter_config.json",
        "title": "格式化参数",
        "description": "格式化并发线程数与回看时间模板",
    },
    "scheduler": {
        "filename": "scheduler_config.json",
        "title": "定时自动更新",
        "description": "容器/后台定时自动抓取、格式化并重新生成全部 M3U Profile",
    },
}


def _playlist_status(playlist_dir: Path) -> dict[str, Any]:
    if not playlist_dir.exists():
        return {"count": 0, "files": []}
    files = sorted(
        playlist_dir.glob("*.m3u"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    items = [
        {
            "name": f.name,
            "size": f.stat().st_size,
            "updated_at": datetime.fromtimestamp(
                f.stat().st_mtime, tz=timezone.utc
            ).isoformat(),
        }
        for f in files
    ]
    return {"count": len(items), "files": items}


def create_app(
    project_dir: str | Path | None = None,
    task_manager: TaskManager | None = None,
) -> FastAPI:
    root_dir = Path(project_dir or Path(__file__).resolve().parents[1])
    static_dir = Path(__file__).resolve().parent / "static"
    cfg = Config(base_dir=root_dir)
    db = cfg.db
    manager = task_manager or TaskManager(project_dir=root_dir, db=db)

    async def _scheduler_loop() -> None:
        while True:
            try:
                await asyncio.sleep(60)
                sched = Config(db=db).get_section("scheduler")
                if not sched.get("enabled", False):
                    continue
                if manager.active_task is not None:
                    continue
                interval_hours = max(0.5, float(sched.get("interval_hours", 6)))
                interval_seconds = interval_hours * 3600
                recent = db.list_task_runs(limit=20)
                last_auto = next(
                    (t for t in recent if t["command"] in {"auto", "all"}),
                    None,
                )
                due = True
                if last_auto and last_auto.get("created_at"):
                    last_dt = datetime.fromisoformat(last_auto["created_at"])
                    elapsed = (datetime.now(timezone.utc) - last_dt).total_seconds()
                    due = elapsed >= interval_seconds
                if due:
                    await manager.start_task("auto", {})
            except asyncio.CancelledError:
                break
            except Exception:
                pass

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        sched_task = asyncio.create_task(_scheduler_loop())
        try:
            yield
        finally:
            sched_task.cancel()
            try:
                await sched_task
            except asyncio.CancelledError:
                pass

    app = FastAPI(title="iptvTool WebUI", version="0.3.0", lifespan=lifespan)
    app.state.task_manager = manager
    app.state.project_dir = root_dir
    app.state.db = db

    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(static_dir / "index.html")

    @app.get("/api/status")
    async def get_status() -> dict[str, Any]:
        current_cfg = Config(db=db)
        common = current_cfg.get_common_config()
        playlist_dir = root_dir / common.get("playlist_dir", "playlist")
        stats = db.get_stats()
        areas = sorted(current_cfg.get_area_codes().keys())
        active = manager.active_task
        return {
            "raw": {
                "exists": stats["raw_count"] > 0,
                "count": stats["raw_count"],
                "updated_at": stats["last_fetch_at"],
            },
            "iptv": {
                "exists": stats["formatted_count"] > 0,
                "count": stats["formatted_count"],
                "updated_at": stats["last_format_at"],
            },
            "changes_count": stats["changes_count"],
            "sort_rules_count": stats["sort_rules_count"],
            "playlists": _playlist_status(playlist_dir),
            "areas": areas,
            "active_task": active.summary() if active else None,
        }

    @app.get("/api/configs")
    async def list_configs() -> dict[str, Any]:
        current_cfg = Config(db=db)
        result: dict[str, Any] = {}
        for key, meta in CONFIG_FILES.items():
            result[key] = {
                "key": key,
                "filename": f"settings:{key}",
                "title": meta["title"],
                "description": meta["description"],
                "data": current_cfg.get_section(key),
            }
        return {"configs": result}

    @app.put("/api/configs/{name}")
    async def update_config(name: str, payload: UpdateConfigRequest) -> dict[str, Any]:
        meta = CONFIG_FILES.get(name)
        if meta is None:
            raise HTTPException(status_code=404, detail=f"Unknown config: {name}")
        if not isinstance(payload.data, dict):
            raise HTTPException(status_code=400, detail="Config payload must be a JSON object")

        current_cfg = Config(db=db)
        current_cfg.save_section(name, payload.data)
        return {
            "key": name,
            "filename": meta["title"],
            "data": payload.data,
        }

    @app.get("/api/sort-rules")
    async def get_sort_rules() -> dict[str, Any]:
        current_cfg = Config(db=db)
        rules_text = db.get_setting("tvg_name_rules")
        if rules_text is None:
            rules_text = default_rules_from_config(current_cfg.get_formatter_config())
        engine = TvgNameRuleEngine(rules_text)

        rules = db.list_sort_rules()
        existing_keys = {
            r["channel_name"].replace(" ", "").casefold() for r in rules
        }
        active_channels = db.load_raw_channels(active_only=True)
        unsorted_channels = sorted(
            {
                engine.apply(
                    str(ch.get("ChannelName") or "").strip(),
                    str(ch.get("UserChannelID") or "").strip(),
                )
                for ch in active_channels
                if str(ch.get("ChannelName") or "").strip()
            }
            - {
                name
                for name in {
                    engine.apply(
                        str(ch.get("ChannelName") or "").strip(),
                        str(ch.get("UserChannelID") or "").strip(),
                    )
                    for ch in active_channels
                    if str(ch.get("ChannelName") or "").strip()
                }
                if name.replace(" ", "").casefold() in existing_keys
            }
        )
        return {
            "rules": rules,
            "unsorted_channels": unsorted_channels,
        }

    @app.put("/api/sort-rules")
    async def update_sort_rules(payload: UpdateSortRulesRequest) -> dict[str, Any]:
        cleaned = [
            (item.group_name.strip(), item.channel_name.strip())
            for item in payload.rules
            if item.channel_name.strip()
        ]
        count = db.replace_sort_rules(cleaned)
        return {"count": count, "rules": db.list_sort_rules()}

    @app.get("/api/tvg-rules")
    async def get_tvg_rules() -> dict[str, Any]:
        current_cfg = Config(db=db)
        default_text = default_rules_from_config(current_cfg.get_formatter_config())
        saved = db.get_setting("tvg_name_rules")
        if saved is None:
            saved = default_text
        return {
            "rules_text": saved,
            "default_text": default_text,
        }

    @app.put("/api/tvg-rules")
    async def update_tvg_rules(payload: UpdateTvgRulesRequest) -> dict[str, Any]:
        try:
            engine = TvgNameRuleEngine(payload.rules_text)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        db.set_setting("tvg_name_rules", payload.rules_text)
        return {
            "rule_count": len(engine.rules),
            "rules_text": payload.rules_text,
        }

    @app.post("/api/tvg-rules/preview")
    async def preview_tvg_rules(payload: PreviewTvgRulesRequest) -> dict[str, Any]:
        try:
            engine = TvgNameRuleEngine(payload.rules_text)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        sample_result = None
        if payload.sample_name.strip():
            sample_result = engine.apply(
                payload.sample_name.strip(), payload.sample_id.strip()
            )

        channels = db.load_raw_channels(active_only=True)
        items: list[dict[str, Any]] = []
        changed_count = 0
        for ch in channels:
            name = str(ch.get("ChannelName") or "").strip()
            tid = str(ch.get("UserChannelID") or "").strip()
            if not name:
                continue
            out = engine.apply(name, tid)
            changed = out != name
            if changed:
                changed_count += 1
            items.append(
                {
                    "channel_id": str(ch.get("ChannelID") or ""),
                    "tvg_id": tid,
                    "channel_name": name,
                    "tvg_name": out,
                    "changed": changed,
                }
            )
        return {
            "rule_count": len(engine.rules),
            "total": len(items),
            "changed_count": changed_count,
            "sample_result": sample_result,
            "items": items,
        }

    @app.get("/api/group-rules")
    async def get_group_rules() -> dict[str, Any]:
        current_cfg = Config(db=db)
        default_text = default_group_rules_from_config(
            current_cfg.get_formatter_config()
        )
        saved = db.get_setting("group_rules")
        if saved is None:
            saved = default_text
        return {
            "rules_text": saved,
            "default_text": default_text,
        }

    @app.put("/api/group-rules")
    async def update_group_rules(payload: UpdateTvgRulesRequest) -> dict[str, Any]:
        try:
            engine = GroupRuleEngine(payload.rules_text)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        db.set_setting("group_rules", payload.rules_text)
        return {
            "rule_count": len(engine.rules),
            "rules_text": payload.rules_text,
        }

    @app.post("/api/group-rules/preview")
    async def preview_group_rules(payload: PreviewTvgRulesRequest) -> dict[str, Any]:
        try:
            group_engine = GroupRuleEngine(payload.rules_text)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        current_cfg = Config(db=db)
        tvg_rules_text = db.get_setting("tvg_name_rules")
        if tvg_rules_text is None:
            tvg_rules_text = default_rules_from_config(
                current_cfg.get_formatter_config()
            )
        tvg_engine = TvgNameRuleEngine(tvg_rules_text)

        sample_result = None
        if payload.sample_name.strip():
            sample_tvg = tvg_engine.apply(
                payload.sample_name.strip(), payload.sample_id.strip()
            )
            sample_result = group_engine.apply(
                sample_tvg, payload.sample_name.strip(), payload.sample_id.strip()
            )

        channels = db.load_raw_channels(active_only=True)
        items: list[dict[str, Any]] = []
        group_counts: dict[str, int] = {}
        for ch in channels:
            name = str(ch.get("ChannelName") or "").strip()
            tid = str(ch.get("UserChannelID") or "").strip()
            if not name:
                continue
            tvg_name = tvg_engine.apply(name, tid)
            group_title = group_engine.apply(tvg_name, name, tid)
            group_counts[group_title] = group_counts.get(group_title, 0) + 1
            items.append(
                {
                    "channel_id": str(ch.get("ChannelID") or ""),
                    "tvg_id": tid,
                    "channel_name": name,
                    "tvg_name": tvg_name,
                    "group_title": group_title,
                }
            )
        return {
            "rule_count": len(group_engine.rules),
            "total": len(items),
            "group_counts": group_counts,
            "sample_result": sample_result,
            "items": items,
        }

    @app.get("/api/profiles")
    async def list_profiles() -> dict[str, Any]:
        current_cfg = Config(db=db)
        tvg_rules_text = db.get_setting("tvg_name_rules")
        if tvg_rules_text is None:
            tvg_rules_text = default_rules_from_config(
                current_cfg.get_formatter_config()
            )
        tvg_engine = TvgNameRuleEngine(tvg_rules_text)

        group_rules_text = db.get_setting("group_rules")
        if group_rules_text is None:
            group_rules_text = default_group_rules_from_config(
                current_cfg.get_formatter_config()
            )
        group_engine = GroupRuleEngine(group_rules_text)

        channels_catalog: list[dict[str, str]] = []
        for ch in db.load_raw_channels(active_only=True):
            tid = str(ch.get("UserChannelID") or "").strip()
            raw_name = str(ch.get("ChannelName") or "").strip()
            if not tid or not raw_name:
                continue
            tvg_name = tvg_engine.apply(raw_name, tid)
            group_title = group_engine.apply(tvg_name, raw_name, tid)
            channels_catalog.append(
                {
                    "user_channel_id": tid,
                    "tvg_name": tvg_name,
                    "channel_name": raw_name,
                    "group_title": group_title,
                }
            )

        return {
            "profiles": db.list_m3u_profiles(),
            "areas": sorted(current_cfg.get_area_codes().keys()),
            "channels": channels_catalog,
        }

    @app.post("/api/profiles")
    async def create_or_update_profile(payload: M3UProfileRequest) -> dict[str, Any]:
        try:
            saved = db.save_m3u_profile(
                payload.model_dump(exclude={"original_name"}),
                original_name=payload.original_name,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return saved

    @app.delete("/api/profiles/{name}")
    async def delete_profile(name: str) -> dict[str, Any]:
        deleted = db.delete_m3u_profile(name)
        if not deleted:
            raise HTTPException(status_code=404, detail=f"Profile not found: {name}")
        return {"deleted": name}

    @app.post("/api/profiles/{name}/generate")
    async def generate_single_profile(name: str) -> dict[str, Any]:
        profile = db.get_m3u_profile(name)
        if profile is None:
            raise HTTPException(status_code=404, detail=f"Profile not found: {name}")
        current_cfg = Config(db=db)
        common = dict(current_cfg.get_common_config())
        common["playlist_dir"] = str(root_dir / common.get("playlist_dir", "playlist"))
        generator = M3UPlaylistGenerator(
            cfg=current_cfg.get_generator_config(),
            common_config=common,
            area_codes=current_cfg.get_area_codes(),
            db=db,
        )
        try:
            result = generator.generate_profile(profile)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if result.get("file_count", 1) == 1:
            result["subscribe_url"] = f"/m3u/{result['output_filename']}"
        return result

    @app.post("/api/profiles/generate-all")
    async def generate_all_profiles_api() -> dict[str, Any]:
        current_cfg = Config(db=db)
        common = dict(current_cfg.get_common_config())
        common["playlist_dir"] = str(root_dir / common.get("playlist_dir", "playlist"))
        generator = M3UPlaylistGenerator(
            cfg=current_cfg.get_generator_config(),
            common_config=common,
            area_codes=current_cfg.get_area_codes(),
            db=db,
        )
        results = generator.generate_all_profiles()
        for item in results:
            item["subscribe_url"] = f"/m3u/{item['output_filename']}"
        return {"results": results, "count": len(results)}

    @app.get("/m3u/{filename}")
    async def serve_m3u(filename: str) -> FileResponse:
        if Path(filename).name != filename or not filename.endswith(".m3u"):
            raise HTTPException(status_code=400, detail="Invalid M3U filename")
        current_cfg = Config(db=db)
        playlist_dir = root_dir / current_cfg.get_common_config().get(
            "playlist_dir", "playlist"
        )
        target = playlist_dir / filename
        if not target.exists():
            raise HTTPException(status_code=404, detail=f"M3U not found: {filename}")
        return FileResponse(target, media_type="audio/x-mpegurl", filename=filename)

    @app.get("/api/changes")
    async def list_changes() -> dict[str, Any]:
        return {
            "changes": db.list_channel_changes(newest_first=True),
            "markdown": db.export_channel_changes_markdown(),
        }

    @app.post("/api/changes")
    async def create_change(payload: ChannelChangeRequest) -> dict[str, Any]:
        if not payload.change_date.strip() or not payload.summary.strip():
            raise HTTPException(status_code=400, detail="日期和更新内容不能为空")
        db.add_channel_change(payload.change_date.strip(), payload.summary.strip())
        return {"changes": db.list_channel_changes(newest_first=True)}

    @app.put("/api/changes/{change_id}")
    async def update_change(
        change_id: int, payload: ChannelChangeRequest
    ) -> dict[str, Any]:
        if not payload.change_date.strip() or not payload.summary.strip():
            raise HTTPException(status_code=400, detail="日期和更新内容不能为空")
        updated = db.update_channel_change(
            change_id, payload.change_date, payload.summary
        )
        if not updated:
            raise HTTPException(status_code=404, detail="Record not found")
        return {"updated": change_id}

    @app.delete("/api/changes/{change_id}")
    async def delete_change(change_id: int) -> dict[str, Any]:
        deleted = db.delete_channel_change(change_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Record not found")
        return {"deleted": change_id}

    @app.get("/api/tasks")
    async def list_tasks() -> dict[str, Any]:
        return {"tasks": manager.list_tasks()}

    @app.get("/api/tasks/{task_id}")
    async def get_task(task_id: str) -> dict[str, Any]:
        detail = manager.get_task_detail(task_id)
        if detail is None:
            raise HTTPException(status_code=404, detail="Task not found")
        return detail

    @app.post("/api/tasks/run")
    async def run_task(payload: RunTaskRequest) -> dict[str, Any]:
        try:
            record = await manager.start_task(payload.command, payload.params)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return record.summary()

    @app.post("/api/tasks/{task_id}/cancel")
    async def cancel_task(task_id: str) -> dict[str, Any]:
        try:
            record = await manager.cancel_task(task_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return record.summary()

    @app.get("/api/tasks/{task_id}/stream")
    async def stream_task(task_id: str, request: Request) -> StreamingResponse:
        try:
            record, queue = manager.subscribe(task_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        async def event_generator():
            try:
                # Replay existing logs first
                snapshot_logs = list(record.logs)
                replayed_seq = record._seq
                for line in snapshot_logs:
                    payload = json.dumps({"line": line}, ensure_ascii=False)
                    yield f"event: log\ndata: {payload}\n\n"

                if record.progress is not None:
                    payload = json.dumps(record.progress, ensure_ascii=False)
                    yield f"event: progress\ndata: {payload}\n\n"

                if record.status != "running":
                    payload = json.dumps(record.summary(), ensure_ascii=False)
                    yield f"event: done\ndata: {payload}\n\n"
                    return

                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        event = await asyncio.wait_for(queue.get(), timeout=15.0)
                    except asyncio.TimeoutError:
                        yield ": keep-alive\n\n"
                        if record.status != "running":
                            payload = json.dumps(
                                record.summary(), ensure_ascii=False
                            )
                            yield f"event: done\ndata: {payload}\n\n"
                            break
                        continue

                    if event["type"] == "log":
                        if event.get("seq", 0) <= replayed_seq:
                            continue
                        payload = json.dumps(
                            {"line": event["line"]}, ensure_ascii=False
                        )
                        yield f"event: log\ndata: {payload}\n\n"
                    elif event["type"] == "progress":
                        payload = json.dumps(event["progress"], ensure_ascii=False)
                        yield f"event: progress\ndata: {payload}\n\n"
                    elif event["type"] == "done":
                        payload = json.dumps(event["task"], ensure_ascii=False)
                        yield f"event: done\ndata: {payload}\n\n"
                        break
            finally:
                manager.unsubscribe(record, queue)

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    return app


app = create_app()
