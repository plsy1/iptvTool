from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class IPTVDatabase:
    """SQLite storage for channels, diffs, sort rules, and WebUI task history."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS channels (
                    channel_id TEXT PRIMARY KEY,
                    channel_name TEXT NOT NULL,
                    user_channel_id TEXT NOT NULL DEFAULT '',
                    channel_url TEXT NOT NULL DEFAULT '',
                    channel_sdp TEXT NOT NULL DEFAULT '',
                    time_shift TEXT NOT NULL DEFAULT '',
                    time_shift_url TEXT NOT NULL DEFAULT '',
                    raw_json TEXT NOT NULL DEFAULT '{}',
                    tvg_id TEXT NOT NULL DEFAULT '',
                    tvg_name TEXT NOT NULL DEFAULT '',
                    group_title TEXT NOT NULL DEFAULT '',
                    mul_live TEXT NOT NULL DEFAULT '',
                    uni_live TEXT NOT NULL DEFAULT '',
                    uni_live_full TEXT NOT NULL DEFAULT '',
                    uni_playback TEXT NOT NULL DEFAULT '',
                    uni_playback_auth TEXT NOT NULL DEFAULT '',
                    is_active INTEGER NOT NULL DEFAULT 1,
                    first_seen_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL,
                    formatted_at TEXT,
                    playback_checked_at TEXT
                );

                CREATE TABLE IF NOT EXISTS channel_baseline (
                    channel_id TEXT PRIMARY KEY,
                    channel_name TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS channel_changes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    change_date TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    added_json TEXT NOT NULL DEFAULT '[]',
                    removed_json TEXT NOT NULL DEFAULT '[]',
                    renamed_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS channel_sort_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    group_name TEXT NOT NULL DEFAULT '',
                    channel_name TEXT NOT NULL,
                    sort_order INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS task_runs (
                    id TEXT PRIMARY KEY,
                    command TEXT NOT NULL,
                    args_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    exit_code INTEGER,
                    created_at TEXT NOT NULL,
                    finished_at TEXT,
                    logs_text TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS m3u_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT NOT NULL DEFAULT '',
                    stream_type TEXT NOT NULL DEFAULT 'unicast',
                    area TEXT NOT NULL DEFAULT 'taian',
                    output_filename TEXT NOT NULL DEFAULT '',
                    udpxy_base_url TEXT NOT NULL DEFAULT '',
                    live_rtsp_prefix TEXT NOT NULL DEFAULT '',
                    catchup_rtsp_prefix TEXT NOT NULL DEFAULT '',
                    player_format TEXT NOT NULL DEFAULT 'standard',
                    enable_catchup INTEGER NOT NULL DEFAULT 1,
                    keep_unicast_query INTEGER NOT NULL DEFAULT 0,
                    exclude_ids_json TEXT NOT NULL DEFAULT '[]',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    updated_at TEXT NOT NULL
                );
                """
            )
            self._ensure_column(
                conn, "channels", "uni_live_full", "TEXT NOT NULL DEFAULT ''"
            )
            self._ensure_column(
                conn, "channels", "uni_playback_auth", "TEXT NOT NULL DEFAULT ''"
            )
            self._ensure_column(
                conn,
                "m3u_profiles",
                "keep_unicast_query",
                "INTEGER NOT NULL DEFAULT 0",
            )

    @staticmethod
    def _ensure_column(
        conn: sqlite3.Connection, table: str, column: str, definition: str
    ) -> None:
        cols = {
            row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()
        }
        if column not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

    # ------------------------------------------------------------------
    # Raw & formatted channels
    # ------------------------------------------------------------------
    def save_raw_channels(self, channels: list[dict[str, Any]]) -> int:
        now = utc_now_iso()
        seen_ids: list[str] = []
        with self.connect() as conn:
            for item in channels:
                channel_name = str(item.get("ChannelName") or "").strip()
                channel_id = str(item.get("ChannelID") or "").strip()
                if not channel_id:
                    if not channel_name:
                        continue
                    channel_id = f"name:{channel_name}"
                seen_ids.append(channel_id)
                conn.execute(
                    """
                    INSERT INTO channels (
                        channel_id, channel_name, user_channel_id,
                        channel_url, channel_sdp, time_shift, time_shift_url,
                        raw_json, is_active, first_seen_at, last_seen_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                    ON CONFLICT(channel_id) DO UPDATE SET
                        channel_name = excluded.channel_name,
                        user_channel_id = excluded.user_channel_id,
                        channel_url = excluded.channel_url,
                        channel_sdp = excluded.channel_sdp,
                        time_shift = excluded.time_shift,
                        time_shift_url = excluded.time_shift_url,
                        raw_json = excluded.raw_json,
                        is_active = 1,
                        last_seen_at = excluded.last_seen_at
                    """,
                    (
                        channel_id,
                        channel_name,
                        str(item.get("UserChannelID") or ""),
                        str(item.get("ChannelURL") or ""),
                        str(item.get("ChannelSDP") or ""),
                        str(item.get("TimeShift") or ""),
                        str(item.get("TimeShiftURL") or ""),
                        json.dumps(item, ensure_ascii=False),
                        now,
                        now,
                    ),
                )

            if seen_ids:
                placeholders = ",".join("?" for _ in seen_ids)
                conn.execute(
                    f"UPDATE channels SET is_active = 0 WHERE channel_id NOT IN ({placeholders})",
                    seen_ids,
                )
        return len(seen_ids)

    def load_raw_channels(self, active_only: bool = True) -> list[dict[str, Any]]:
        query = "SELECT raw_json, channel_id, channel_name, user_channel_id, channel_url, channel_sdp, time_shift, time_shift_url FROM channels"
        if active_only:
            query += " WHERE is_active = 1"
        query += " ORDER BY CAST(NULLIF(user_channel_id, '') AS INTEGER), channel_id"
        with self.connect() as conn:
            rows = conn.execute(query).fetchall()
        results: list[dict[str, Any]] = []
        for row in rows:
            try:
                raw = json.loads(row["raw_json"]) if row["raw_json"] else {}
            except json.JSONDecodeError:
                raw = {}
            if not raw:
                raw = {
                    "ChannelID": row["channel_id"],
                    "ChannelName": row["channel_name"],
                    "UserChannelID": row["user_channel_id"],
                    "ChannelURL": row["channel_url"],
                    "ChannelSDP": row["channel_sdp"],
                    "TimeShift": row["time_shift"],
                    "TimeShiftURL": row["time_shift_url"],
                }
            results.append(raw)
        return results

    def save_formatted_channels(self, records: list[dict[str, Any]]) -> int:
        now = utc_now_iso()
        with self.connect() as conn:
            for rec in records:
                channel_id = str(rec.get("ChannelID") or "").strip()
                channel_name = str(rec.get("ChannelName") or "").strip()
                if not channel_id:
                    channel_id = f"name:{channel_name}"
                conn.execute(
                    """
                    INSERT INTO channels (
                        channel_id, channel_name, user_channel_id,
                        tvg_id, tvg_name, group_title,
                        mul_live, uni_live, uni_live_full, uni_playback, uni_playback_auth,
                        is_active, first_seen_at, last_seen_at, formatted_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?)
                    ON CONFLICT(channel_id) DO UPDATE SET
                        channel_name = excluded.channel_name,
                        tvg_id = excluded.tvg_id,
                        tvg_name = excluded.tvg_name,
                        group_title = excluded.group_title,
                        mul_live = excluded.mul_live,
                        uni_live = excluded.uni_live,
                        uni_live_full = excluded.uni_live_full,
                        uni_playback = excluded.uni_playback,
                        uni_playback_auth = excluded.uni_playback_auth,
                        formatted_at = excluded.formatted_at
                    """,
                    (
                        channel_id,
                        channel_name,
                        str(rec.get("tvg_id") or ""),
                        str(rec.get("tvg_id") or ""),
                        str(rec.get("tvg_name") or ""),
                        str(rec.get("group_title") or ""),
                        str(rec.get("mul_live") or ""),
                        str(rec.get("uni_live") or ""),
                        str(rec.get("uni_live_full") or ""),
                        str(rec.get("uni_playback") or ""),
                        str(rec.get("uni_playback_auth") or ""),
                        now,
                        now,
                        now,
                    ),
                )
        return len(records)

    def update_playback_channels(self, records: list[dict[str, Any]]) -> int:
        now = utc_now_iso()
        with self.connect() as conn:
            for rec in records:
                channel_id = str(rec.get("ChannelID") or "").strip()
                if not channel_id:
                    channel_id = f"name:{rec.get('ChannelName', '')}"
                conn.execute(
                    """
                    UPDATE channels
                    SET uni_playback = ?, playback_checked_at = ?
                    WHERE channel_id = ?
                    """,
                    (str(rec.get("uni_playback") or ""), now, channel_id),
                )
        return len(records)

    def load_formatted_channels(self, active_only: bool = True) -> list[dict[str, Any]]:
        query = (
            "SELECT channel_id, channel_name, tvg_id, tvg_name, group_title, "
            "mul_live, uni_live, uni_live_full, uni_playback, uni_playback_auth "
            "FROM channels WHERE formatted_at IS NOT NULL"
        )
        if active_only:
            query += " AND is_active = 1"
        query += " ORDER BY CAST(NULLIF(tvg_id, '') AS INTEGER), channel_id"
        with self.connect() as conn:
            rows = conn.execute(query).fetchall()
        return [
            {
                "ChannelID": row["channel_id"],
                "ChannelName": row["channel_name"],
                "tvg_id": row["tvg_id"],
                "tvg_name": row["tvg_name"],
                "group_title": row["group_title"],
                "mul_live": row["mul_live"],
                "uni_live": row["uni_live"],
                "uni_live_full": row["uni_live_full"],
                "uni_playback": row["uni_playback"],
                "uni_playback_auth": row["uni_playback_auth"],
            }
            for row in rows
        ]

    # ------------------------------------------------------------------
    # Diff baseline & change history
    # ------------------------------------------------------------------
    def get_baseline_entries(self) -> list[tuple[str, str]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT channel_id, channel_name FROM channel_baseline ORDER BY channel_id"
            ).fetchall()
        return [(row["channel_id"], row["channel_name"]) for row in rows]

    def replace_baseline(self, entries: list[tuple[str, str]]) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM channel_baseline")
            conn.executemany(
                "INSERT OR REPLACE INTO channel_baseline (channel_id, channel_name) VALUES (?, ?)",
                [(cid, name) for cid, name in entries if cid],
            )

    def add_channel_change(
        self,
        change_date: str,
        summary: str,
        added: list[str] | None = None,
        removed: list[str] | None = None,
        renamed: list[tuple[str, str]] | None = None,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO channel_changes (
                    change_date, summary, added_json, removed_json, renamed_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    change_date,
                    summary,
                    json.dumps(added or [], ensure_ascii=False),
                    json.dumps(removed or [], ensure_ascii=False),
                    json.dumps(
                        [[old, new] for old, new in (renamed or [])],
                        ensure_ascii=False,
                    ),
                    utc_now_iso(),
                ),
            )

    def list_channel_changes(self, newest_first: bool = False) -> list[dict[str, Any]]:
        order = "DESC" if newest_first else "ASC"
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, change_date, summary, added_json, removed_json, renamed_json, created_at "
                f"FROM channel_changes ORDER BY id {order}"
            ).fetchall()
        return [
            {
                "id": row["id"],
                "change_date": row["change_date"],
                "summary": row["summary"],
                "added": json.loads(row["added_json"]),
                "removed": json.loads(row["removed_json"]),
                "renamed": json.loads(row["renamed_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def update_channel_change(
        self, change_id: int, change_date: str, summary: str
    ) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE channel_changes SET change_date = ?, summary = ? WHERE id = ?",
                (change_date.strip(), summary.strip(), change_id),
            )
            return cur.rowcount > 0

    def delete_channel_change(self, change_id: int) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "DELETE FROM channel_changes WHERE id = ?",
                (change_id,),
            )
            return cur.rowcount > 0

    def export_channel_changes_markdown(self) -> str:
        changes = self.list_channel_changes()
        lines = [
            "| 时间 | 更新内容 |",
            "| ---- | -------- |",
        ]
        for row in changes:
            lines.append(f"| {row['change_date']} | {row['summary']} |")
        return "\n".join(lines) + "\n"

    # ------------------------------------------------------------------
    # Channel sort rules
    # ------------------------------------------------------------------
    def replace_sort_rules(self, rules: list[tuple[str, str]]) -> int:
        with self.connect() as conn:
            conn.execute("DELETE FROM channel_sort_rules")
            conn.executemany(
                "INSERT INTO channel_sort_rules (group_name, channel_name, sort_order) VALUES (?, ?, ?)",
                [
                    (group_name, channel_name, idx)
                    for idx, (group_name, channel_name) in enumerate(rules, start=1)
                ],
            )
        return len(rules)

    def get_sort_order(self) -> list[str]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT channel_name FROM channel_sort_rules ORDER BY sort_order ASC"
            ).fetchall()
        return [row["channel_name"] for row in rows]

    def list_sort_rules(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, group_name, channel_name, sort_order "
                "FROM channel_sort_rules ORDER BY sort_order ASC"
            ).fetchall()
        return [
            {
                "id": row["id"],
                "group_name": row["group_name"],
                "channel_name": row["channel_name"],
                "sort_order": row["sort_order"],
            }
            for row in rows
        ]

    # ------------------------------------------------------------------
    # WebUI task runs
    # ------------------------------------------------------------------
    def save_task_run(
        self,
        task_id: str,
        command: str,
        args: list[str],
        status: str,
        created_at: str,
        finished_at: str | None = None,
        exit_code: int | None = None,
        logs: list[str] | None = None,
    ) -> None:
        logs_text = "\n".join(logs) if logs is not None else ""
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO task_runs (
                    id, command, args_json, status, exit_code,
                    created_at, finished_at, logs_text
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status = excluded.status,
                    exit_code = excluded.exit_code,
                    finished_at = excluded.finished_at,
                    logs_text = excluded.logs_text
                """,
                (
                    task_id,
                    command,
                    json.dumps(args, ensure_ascii=False),
                    status,
                    exit_code,
                    created_at,
                    finished_at,
                    logs_text,
                ),
            )

    def list_task_runs(self, limit: int = 30) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, command, args_json, status, exit_code, created_at, finished_at, logs_text "
                "FROM task_runs ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        items: list[dict[str, Any]] = []
        for row in rows:
            logs_text = row["logs_text"] or ""
            log_count = len(logs_text.splitlines()) if logs_text else 0
            items.append(
                {
                    "id": row["id"],
                    "command": row["command"],
                    "args": json.loads(row["args_json"]),
                    "status": row["status"],
                    "created_at": row["created_at"],
                    "finished_at": row["finished_at"],
                    "exit_code": row["exit_code"],
                    "log_count": log_count,
                }
            )
        return items

    def get_task_run(self, task_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, command, args_json, status, exit_code, created_at, finished_at, logs_text "
                "FROM task_runs WHERE id = ?",
                (task_id,),
            ).fetchone()
        if row is None:
            return None
        logs_text = row["logs_text"] or ""
        logs = logs_text.splitlines() if logs_text else []
        return {
            "id": row["id"],
            "command": row["command"],
            "args": json.loads(row["args_json"]),
            "status": row["status"],
            "created_at": row["created_at"],
            "finished_at": row["finished_at"],
            "exit_code": row["exit_code"],
            "log_count": len(logs),
            "logs": logs,
        }

    # ------------------------------------------------------------------
    # Key-value settings
    # ------------------------------------------------------------------
    def get_setting(self, key: str, default: str | None = None) -> str | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT value FROM settings WHERE key = ?",
                (key,),
            ).fetchone()
        return row["value"] if row is not None else default

    def set_setting(self, key: str, value: str) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = excluded.updated_at
                """,
                (key, value, utc_now_iso()),
            )

    # ------------------------------------------------------------------
    # M3U Profiles
    # ------------------------------------------------------------------
    @staticmethod
    def _row_to_profile(row: sqlite3.Row) -> dict[str, Any]:
        name = row["name"]
        fmt = row["player_format"] or "aptv"
        if fmt == "standard":
            fmt = "aptv"
        return {
            "id": row["id"],
            "name": name,
            "description": row["description"],
            "stream_type": row["stream_type"],
            "area": row["area"],
            "output_filename": row["output_filename"] or f"{name}.m3u",
            "udpxy_base_url": row["udpxy_base_url"],
            "live_rtsp_prefix": row["live_rtsp_prefix"],
            "catchup_rtsp_prefix": row["catchup_rtsp_prefix"],
            "player_format": fmt,
            "enable_catchup": bool(row["enable_catchup"]),
            "keep_unicast_query": bool(row["keep_unicast_query"]),
            "exclude_ids": json.loads(row["exclude_ids_json"] or "[]"),
            "enabled": bool(row["enabled"]),
            "updated_at": row["updated_at"],
        }

    def list_m3u_profiles(self, enabled_only: bool = False) -> list[dict[str, Any]]:
        query = "SELECT * FROM m3u_profiles"
        if enabled_only:
            query += " WHERE enabled = 1"
        query += " ORDER BY id ASC"
        with self.connect() as conn:
            rows = conn.execute(query).fetchall()
        return [self._row_to_profile(r) for r in rows]

    def get_m3u_profile(self, name: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM m3u_profiles WHERE name = ?",
                (name,),
            ).fetchone()
        return self._row_to_profile(row) if row is not None else None

    def save_m3u_profile(
        self,
        profile: dict[str, Any],
        original_name: str | None = None,
    ) -> dict[str, Any]:
        name = str(profile.get("name") or "").strip()
        if not name:
            raise ValueError("Profile name is required")
        stream_type = str(profile.get("stream_type") or "unicast").strip()
        if stream_type not in {"unicast", "multicast"}:
            raise ValueError("stream_type must be 'unicast' or 'multicast'")
        player_format = str(profile.get("player_format") or "aptv").strip()
        if player_format == "standard":
            player_format = "aptv"
        if player_format not in {"aptv", "ku9", "rtp2httpd", "all"}:
            raise ValueError(
                "player_format must be 'aptv', 'ku9', 'rtp2httpd', or 'all'"
            )
        output_filename = str(profile.get("output_filename") or "").strip() or f"{name}.m3u"
        if not output_filename.endswith(".m3u"):
            output_filename += ".m3u"
        exclude_ids = sorted(
            {str(x).strip() for x in (profile.get("exclude_ids") or []) if str(x).strip()},
            key=lambda x: (int(x) if x.isdigit() else 999999, x),
        )
        now = utc_now_iso()
        old_name = str(original_name or "").strip()
        with self.connect() as conn:
            if old_name and old_name != name:
                exists = conn.execute(
                    "SELECT 1 FROM m3u_profiles WHERE name = ?", (name,)
                ).fetchone()
                if exists is not None:
                    raise ValueError(f"Profile '{name}' already exists")
                cur = conn.execute(
                    """
                    UPDATE m3u_profiles SET
                        name = ?,
                        description = ?,
                        stream_type = ?,
                        area = ?,
                        output_filename = ?,
                        udpxy_base_url = ?,
                        live_rtsp_prefix = ?,
                        catchup_rtsp_prefix = ?,
                        player_format = ?,
                        enable_catchup = ?,
                        keep_unicast_query = ?,
                        exclude_ids_json = ?,
                        enabled = ?,
                        updated_at = ?
                    WHERE name = ?
                    """,
                    (
                        name,
                        str(profile.get("description") or "").strip(),
                        stream_type,
                        str(profile.get("area") or "taian").strip(),
                        output_filename,
                        str(profile.get("udpxy_base_url") or "").strip(),
                        str(profile.get("live_rtsp_prefix") or "").strip(),
                        str(profile.get("catchup_rtsp_prefix") or "").strip(),
                        player_format,
                        1 if profile.get("enable_catchup", True) else 0,
                        1 if profile.get("keep_unicast_query", False) else 0,
                        json.dumps(exclude_ids, ensure_ascii=False),
                        1 if profile.get("enabled", True) else 0,
                        now,
                        old_name,
                    ),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Profile '{old_name}' not found")
            else:
                conn.execute(
                    """
                    INSERT INTO m3u_profiles (
                        name, description, stream_type, area, output_filename,
                        udpxy_base_url, live_rtsp_prefix, catchup_rtsp_prefix,
                        player_format, enable_catchup, keep_unicast_query,
                        exclude_ids_json, enabled, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(name) DO UPDATE SET
                        description = excluded.description,
                        stream_type = excluded.stream_type,
                        area = excluded.area,
                        output_filename = excluded.output_filename,
                        udpxy_base_url = excluded.udpxy_base_url,
                        live_rtsp_prefix = excluded.live_rtsp_prefix,
                        catchup_rtsp_prefix = excluded.catchup_rtsp_prefix,
                        player_format = excluded.player_format,
                        enable_catchup = excluded.enable_catchup,
                        keep_unicast_query = excluded.keep_unicast_query,
                        exclude_ids_json = excluded.exclude_ids_json,
                        enabled = excluded.enabled,
                        updated_at = excluded.updated_at
                    """,
                    (
                        name,
                        str(profile.get("description") or "").strip(),
                        stream_type,
                        str(profile.get("area") or "taian").strip(),
                        output_filename,
                        str(profile.get("udpxy_base_url") or "").strip(),
                        str(profile.get("live_rtsp_prefix") or "").strip(),
                        str(profile.get("catchup_rtsp_prefix") or "").strip(),
                        player_format,
                        1 if profile.get("enable_catchup", True) else 0,
                        1 if profile.get("keep_unicast_query", False) else 0,
                        json.dumps(exclude_ids, ensure_ascii=False),
                        1 if profile.get("enabled", True) else 0,
                        now,
                    ),
                )
        saved = self.get_m3u_profile(name)
        assert saved is not None
        return saved

    def delete_m3u_profile(self, name: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM m3u_profiles WHERE name = ?", (name,))
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Overview statistics
    # ------------------------------------------------------------------
    def get_stats(self) -> dict[str, Any]:
        with self.connect() as conn:
            raw_count = conn.execute(
                "SELECT COUNT(*) FROM channels WHERE is_active = 1"
            ).fetchone()[0]
            formatted_count = conn.execute(
                "SELECT COUNT(*) FROM channels WHERE is_active = 1 AND formatted_at IS NOT NULL"
            ).fetchone()[0]
            last_fetch = conn.execute(
                "SELECT MAX(last_seen_at) FROM channels WHERE is_active = 1"
            ).fetchone()[0]
            last_format = conn.execute(
                "SELECT MAX(formatted_at) FROM channels WHERE is_active = 1"
            ).fetchone()[0]
            changes_count = conn.execute(
                "SELECT COUNT(*) FROM channel_changes"
            ).fetchone()[0]
            sort_count = conn.execute(
                "SELECT COUNT(*) FROM channel_sort_rules"
            ).fetchone()[0]
        return {
            "db_path": str(self.db_path),
            "raw_count": raw_count,
            "formatted_count": formatted_count,
            "last_fetch_at": last_fetch,
            "last_format_at": last_format,
            "changes_count": changes_count,
            "sort_rules_count": sort_count,
        }


def get_database(common_config: dict[str, Any], base_dir: str | Path | None = None) -> IPTVDatabase:
    data_dir = Path(common_config.get("data_dir", "data"))
    if base_dir is not None and not data_dir.is_absolute():
        data_dir = Path(base_dir) / data_dir
    db_file_name = common_config.get("db_file_name", "iptv.db")
    return IPTVDatabase(data_dir / db_file_name)
