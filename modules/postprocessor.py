import os
import re
from collections import Counter
from urllib.parse import urlparse, urlunparse
from helpers.postprocessor import *
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional
from datetime import datetime, timedelta, timezone
from modules.db import IPTVDatabase, get_database


class PostProcessor:
    def __init__(
        self,
        cfg: dict,
        common_config: dict,
        workers: Optional[int] = None,
        db: Optional[IPTVDatabase] = None,
    ):
        self.db = db or get_database(common_config)
        self.process_channel_keywords = cfg.get("process_channel_keywords")
        self.workers = workers or cfg.get("workers", 10)
        self.playback_offset = cfg.get("playback_offset", 7)
        self.playback_minutes_ago = cfg.get("playback_minutes_ago", 30)
        self.playback_hosts = cfg.get("playback_hosts", [])
        self.auth_test_channel_name = cfg.get("auth_test_channel_name", "")

    def if_auth(self):
        data = self.db.load_raw_channels(active_only=True)
        for channel in data:
            if channel.get("ChannelName") == self.auth_test_channel_name:
                match = re.search(r"rtsp://\S+", channel.get("ChannelSDP", ""))
                if match:
                    tmp = match.group(0)
                    from utils.ffmpeg import get_rtsp_redirect_chain

                    redirects = get_rtsp_redirect_chain(tmp)
                    for idx, url in enumerate(redirects, start=1):
                        print(f"[PostProcessor] Redirect #{idx}: {url}")
                    auth_required = any(
                        (urlparse(url).hostname or "").startswith("222.")
                        for url in redirects
                    )
                    if auth_required:
                        print("[PostProcessor] Authentication required (222.* node detected).")
                    elif len(redirects) == 2:
                        print("[PostProcessor] No Authentication required.")
                    else:
                        print(
                            "[PostProcessor] Unable to determine authentication status."
                        )

    @staticmethod
    def _parse_channel_list_lines(lines):
        entries = []
        has_ids = False
        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue
            if "\t" in line:
                channel_id, channel_name = line.split("\t", 1)
                entries.append((channel_id.strip(), channel_name.strip()))
                has_ids = True
            else:
                entries.append((None, line))
        return entries, has_ids

    @staticmethod
    def _compute_channel_diff(existing_entries, current_entries, use_id_matching):
        if not use_id_matching:
            existing_names = [name for _, name in existing_entries]
            current_names = [name for _, name in current_entries]
            existing_counts = Counter(existing_names)
            current_counts = Counter(current_names)
            added = list(
                dict.fromkeys(
                    name
                    for name in current_names
                    if current_counts[name] > existing_counts[name]
                )
            )
            removed = list(
                dict.fromkeys(
                    name
                    for name in existing_names
                    if existing_counts[name] > current_counts[name]
                )
            )
            return added, removed, []

        old_by_id = {cid: name for cid, name in existing_entries if cid}
        new_by_id = {cid: name for cid, name in current_entries if cid}

        renamed = list(
            dict.fromkeys(
                (old_by_id[cid], new_name)
                for cid, new_name in new_by_id.items()
                if cid in old_by_id and old_by_id[cid] != new_name
            )
        )

        only_new_names = [
            new_by_id[cid] for cid in new_by_id if cid not in old_by_id
        ]
        only_old_names = [
            old_by_id[cid] for cid in old_by_id if cid not in new_by_id
        ]

        old_name_counts = Counter(only_old_names)
        remaining_new = []
        for name in only_new_names:
            if old_name_counts[name] > 0:
                old_name_counts[name] -= 1
            else:
                remaining_new.append(name)

        new_name_counts = Counter(only_new_names)
        remaining_old = []
        for name in only_old_names:
            if new_name_counts[name] > 0:
                new_name_counts[name] -= 1
            else:
                remaining_old.append(name)

        added = list(dict.fromkeys(remaining_new))
        removed = list(dict.fromkeys(remaining_old))
        return added, removed, renamed

    def diff(self):
        try:
            data = self.db.load_raw_channels(active_only=True)
            current_entries = [
                (str(item.get("ChannelID") or "").strip(), str(item["ChannelName"]).strip())
                for item in data
                if item.get("ChannelName")
            ]

            existing_entries = self.db.get_baseline_entries()
            use_id_matching = (
                bool(existing_entries)
                and all(cid for cid, _ in existing_entries)
                and all(cid for cid, _ in current_entries)
            )
            added, removed, renamed = self._compute_channel_diff(
                existing_entries, current_entries, use_id_matching
            )

            if not added and not removed and not renamed:
                print("[PostProcessor] Channel list has not changed")
            else:
                parts = []
                if added:
                    parts.append("New channel added: " + ", ".join(added))
                if removed:
                    parts.append("Channel removed: " + ", ".join(removed))
                if renamed:
                    parts.append(
                        "Channel renamed: "
                        + ", ".join(f"{old} -> {new}" for old, new in renamed)
                    )

                print("[PostProcessor] " + "\n".join(parts))

                now_str = datetime.now().strftime("%Y-%m-%d")
                updates = []
                if added:
                    updates.append("上线频道: " + ", ".join(added))
                if removed:
                    updates.append("下线频道: " + ", ".join(removed))
                if renamed:
                    updates.append(
                        "改名频道: "
                        + ", ".join(f"{old} -> {new}" for old, new in renamed)
                    )
                updates_str = "; ".join(updates)

                self.db.add_channel_change(
                    change_date=now_str,
                    summary=updates_str,
                    added=added,
                    removed=removed,
                    renamed=renamed,
                )

            self.db.replace_baseline(
                [(cid, name) for cid, name in current_entries if cid]
            )

        except Exception as e:
            print(f"[PostProcessor]: {e}")

    def process_playback(self, offset: Optional[int] = None):
        offset = offset or self.playback_offset
        results = []
        web_progress = os.environ.get("IPTV_WEB_PROGRESS") == "1"
        print("[PostProcessor] Starting to find playback URLs.")
        data = self.db.load_formatted_channels(active_only=True)
        total = len(data)
        done = 0
        if web_progress and total > 0:
            print(f"@@PROGRESS@@ 0/{total} 正在探测回看地址", flush=True)

        with ThreadPoolExecutor(max_workers=self.workers) as executor:
            futures = [executor.submit(self.find_playback, ch, offset) for ch in data]
            for fut in as_completed(futures):
                results.append(fut.result())
                done += 1
                if web_progress:
                    print(f"@@PROGRESS@@ {done}/{total} 正在探测回看地址", flush=True)

        results = self.sort_results(results)
        self.db.update_playback_channels(results)
        print(f"[PostProcessor] Updated playback URLs for {len(results)} channels.")

    def find_playback(self, channel, offset):
        uni_playback = channel.get("uni_playback")
        channel_name = channel.get("ChannelName")

        if not channel_name:
            return channel

        if not uni_playback:
            live = channel.get("uni_live", "")
            parsed_live = urlparse(live)
            media_id = re.search(r"(ch\d+)", parsed_live.path)
            if parsed_live.hostname and media_id:
                netloc = (
                    f"{parsed_live.hostname}:"
                    f"{parsed_live.port or 1554}"
                )
                uni_playback = urlunparse(
                    (
                        parsed_live.scheme,
                        netloc,
                        (
                            "/iptv/Tvod/iptv/001/001/"
                            f"{media_id.group(1)}.rsc"
                        ),
                        "",
                        (
                            "tvdr=${(b)yyyyMMddHHmmss:utc}GMT-"
                            "${(e)yyyyMMddHHmmss:utc}GMT"
                        ),
                        "",
                    )
                )

        if not uni_playback:
            return channel

        if (
            self.process_channel_keywords
            and not any(
                keyword in channel_name
                for keyword in self.process_channel_keywords
            )
        ):
            return channel

        now = datetime.now(timezone.utc)
        begin_time = (
            now - timedelta(minutes=self.playback_minutes_ago)
        ).strftime("%Y%m%d%H%M%S")
        end_time = (
            now - timedelta(minutes=self.playback_minutes_ago - 3)
        ).strftime("%Y%m%d%H%M%S")

        candidates = [uni_playback]
        parsed = urlparse(uni_playback)
        for host in self.playback_hosts:
            netloc = f"{host}:{parsed.port or 554}"
            candidates.append(
                urlunparse(
                    (
                        parsed.scheme,
                        netloc,
                        parsed.path,
                        parsed.params,
                        parsed.query,
                        parsed.fragment,
                    )
                )
            )
        candidates = list(dict.fromkeys(candidates))

        for candidate in candidates:
            filled = candidate.replace(
                "${(b)yyyyMMddHHmmss:utc}", begin_time
            ).replace(
                "${(e)yyyyMMddHHmmss:utc}", end_time
            )
            if test_ffmpeg_rtsp(filled):
                channel["uni_playback"] = candidate
                host = urlparse(candidate).hostname
                print(
                    f"- [PostProcessor] {channel_name}: "
                    f"playback available on {host}."
                )
                return channel

        channel["uni_playback"] = ""
        print(f"- [PostProcessor] {channel_name} has no available playback URL.")
        return channel

    def sort_results(self, results):
        try:
            results.sort(key=lambda x: int(x["tvg_id"]))
        except ValueError:
            results.sort(key=lambda x: x["tvg_id"])
        return results

    def save_results(self, filename: str, results):
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
