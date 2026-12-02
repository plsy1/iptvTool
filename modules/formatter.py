import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
from typing import Optional
from urllib.parse import urlparse, urlsplit, urlunsplit
from modules.db import IPTVDatabase, get_database
from modules.group_rules import GroupRuleEngine, default_group_rules_from_config
from modules.tvg_rules import TvgNameRuleEngine, default_rules_from_config


class Formatter:
    AUTH_TIMESHIFT_QUERY = (
        "utcprogrambegin=${(b)yyyyMMddHHmmss:utc}"
        "&utcprogramend=${(e)yyyyMMddHHmmss:utc}"
    )

    def __init__(
        self,
        cfg: dict,
        common_config: dict,
        workers: Optional[int] = None,
        db: Optional[IPTVDatabase] = None,
    ):
        self.db = db or get_database(common_config)
        self.timeshift = cfg.get("timeshift")
        self.workers = workers or cfg.get("workers", 10)
        rules_text = self.db.get_setting("tvg_name_rules")
        if rules_text is None:
            rules_text = default_rules_from_config(cfg)
        self.tvg_engine = TvgNameRuleEngine(rules_text)

        group_rules_text = self.db.get_setting("group_rules")
        if group_rules_text is None:
            group_rules_text = default_group_rules_from_config(cfg)
        self.group_engine = GroupRuleEngine(group_rules_text)

        self.results = []
        self.not_found = []


    @classmethod
    def _build_auth_playback_url(cls, channel: dict) -> str:
        """Build authenticated catch-up URL from TimeShiftURL or ChannelSDP."""
        source = str(
            channel.get("TimeShiftURL") or channel.get("ChannelSDP") or ""
        )
        match = re.search(r"rtsp://[^|\s]+", source)
        if not match:
            return ""
        parsed = urlsplit(match.group(0))
        path = re.sub(r"\.sdp$", ".mpg", parsed.path, flags=re.IGNORECASE)
        query = parsed.query
        query = (
            f"{query}&{cls.AUTH_TIMESHIFT_QUERY}"
            if query
            else cls.AUTH_TIMESHIFT_QUERY
        )
        return urlunsplit(
            (parsed.scheme, parsed.netloc, path, query, parsed.fragment)
        )

    def run(self):
        raw_data = self.load_raw()
        self.process_all(raw_data)
        self.sort_results()
        self.save_results()
        self.report_not_found()

    def _process_channel(self, channel):
        ChannelName = str(channel.get("ChannelName") or "")
        ChannelID = str(channel.get("ChannelID") or "")
        tvg_id = str(channel.get("UserChannelID") or "")

        tvg_name = self.tvg_engine.apply(ChannelName, tvg_id)
        group_title = self.group_engine.apply(tvg_name, ChannelName, tvg_id)

        channel_url = str(channel.get("ChannelURL") or "")
        mul_live = (
            channel_url.replace("igmp://", "rtp://", 1)
            if channel_url.startswith("igmp://")
            else channel_url
        )
        uni_live = ""
        uni_live_full = ""
        uni_playback = ""
        uni_playback_auth = self._build_auth_playback_url(channel)
        warnings = None

        match = re.search(
            r"rtsp://\S+",
            str(channel.get("ChannelSDP") or ""),
        )
        if match:
            from utils.ffmpeg import get_rtsp_redirect_chain

            redirects = get_rtsp_redirect_chain(
                match.group(0),
                max_redirects=6,
                timeout=5,
            )
            if redirects:
                uni_live_full = redirects[-1]
                uni_live = uni_live_full.split("?", 1)[0]
                parsed = urlparse(uni_live)
                media_id = re.search(r"(ch\d+)", parsed.path)
                if parsed.hostname and media_id:
                    uni_playback = (
                        f"{parsed.scheme}://{parsed.netloc}"
                        "/iptv/Tvod/iptv/001/001/"
                        f"{media_id.group(1)}.rsc?tvdr={self.timeshift}"
                    )
            else:
                warnings = (
                    f"[Formatter] no final redirect for channel: "
                    f"{ChannelName}"
                )
        else:
            warnings = (
                f"[Formatter] no RTSP source for channel: {ChannelName}"
            )

        record = {
            "ChannelID": ChannelID,
            "ChannelName": ChannelName,
            "tvg_id": tvg_id,
            "tvg_name": tvg_name,
            "group_title": group_title,
            "mul_live": mul_live,
            "uni_live": uni_live,
            "uni_live_full": uni_live_full,
            "uni_playback": uni_playback,
            "uni_playback_auth": uni_playback_auth,
        }

        return record, warnings

    def load_raw(self):
        return self.db.load_raw_channels(active_only=True)

    def process_all(self, json_data):
        web_progress = os.environ.get("IPTV_WEB_PROGRESS") == "1"
        total = len(json_data)
        done = 0
        if web_progress and total > 0:
            print(f"@@PROGRESS@@ 0/{total} 正在格式化频道", flush=True)
        with ThreadPoolExecutor(max_workers=self.workers) as executor:
            futures = {
                executor.submit(self._process_channel, ch): ch for ch in json_data
            }
            for future in tqdm(
                as_completed(futures),
                total=total,
                desc="[Formatter] Formatting raw data",
                disable=web_progress,
            ):
                record, warning = future.result()
                self.results.append(record)
                if warning:
                    self.not_found.append(warning)
                done += 1
                if web_progress:
                    print(f"@@PROGRESS@@ {done}/{total} 正在格式化频道", flush=True)

    def sort_results(self):
        try:
            self.results.sort(key=lambda x: int(x["tvg_id"]))
        except ValueError:
            self.results.sort(key=lambda x: x["tvg_id"])

    def save_results(self):
        count = self.db.save_formatted_channels(self.results)
        print(f"[Formatter] Saved {count} formatted channels to database.")

    def report_not_found(self):
        if self.not_found:
            print("[Formatter] Encountered some issues:")
            for msg in self.not_found:
                print(f"- {msg}")
        else:
            print("[Formatter] All good.")
