from __future__ import annotations

import json
from pathlib import Path

from modules.db import IPTVDatabase

PROJECT_DIR = Path(__file__).resolve().parents[1]


def parse_sort_file(path: Path) -> list[tuple[str, str]]:
    rules: list[tuple[str, str]] = []
    current_group = ""
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            current_group = line.lstrip("#").strip()
            continue
        rules.append((current_group, line))
    return rules


def parse_channel_change_md(path: Path) -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line.startswith("|"):
            continue
        parts = [p.strip() for p in line.strip("|").split("|")]
        if len(parts) < 2:
            continue
        date_str, summary = parts[0], parts[1]
        if date_str in {"时间", ""} or set(date_str) <= {"-"}:
            continue
        entries.append((date_str, summary))
    return entries


def migrate_all(project_dir: Path = PROJECT_DIR) -> IPTVDatabase:
    db = IPTVDatabase(project_dir / "data" / "iptv.db")

    raw_path = project_dir / "data" / "raw.json"
    if raw_path.exists():
        raw_data = json.loads(raw_path.read_text(encoding="utf-8"))
        if isinstance(raw_data, list) and raw_data:
            count = db.save_raw_channels(raw_data)
            baseline = [
                (str(item.get("ChannelID") or "").strip(), str(item.get("ChannelName") or "").strip())
                for item in raw_data
                if item.get("ChannelID") and item.get("ChannelName")
            ]
            if baseline and not db.get_baseline_entries():
                db.replace_baseline(baseline)
            print(f"[Migrate] Imported {count} raw channels and {len(baseline)} baseline entries.")

    iptv_path = project_dir / "data" / "iptv.json"
    if iptv_path.exists():
        try:
            formatted = json.loads(iptv_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            formatted = []
        if isinstance(formatted, list) and formatted:
            count = db.save_formatted_channels(formatted)
            print(f"[Migrate] Imported {count} formatted channels.")

    change_path = project_dir / "data" / "channel_change.md"
    if change_path.exists() and not db.list_channel_changes():
        changes = parse_channel_change_md(change_path)
        for change_date, summary in changes:
            db.add_channel_change(change_date, summary)
        print(f"[Migrate] Imported {len(changes)} channel change records.")

    sort_path = project_dir / "config" / "channel_sort"
    if sort_path.exists() and not db.get_sort_order():
        rules = parse_sort_file(sort_path)
        count = db.replace_sort_rules(rules)
        print(f"[Migrate] Imported {count} channel sort rules.")

    return db


if __name__ == "__main__":
    migrate_all()
