import os
import re
import unicodedata
from pathlib import Path
from typing import Optional
from tqdm import tqdm
from datetime import datetime, timedelta, timezone
from modules.db import IPTVDatabase, get_database
from modules.group_rules import GroupRuleEngine
from modules.tvg_rules import TvgNameRuleEngine


class M3UPlaylistGenerator:
    CCTV_VARIANT_SUFFIXES = {"+", "K", "欧洲", "美洲"}
    PLAYER_FORMATS = ("aptv", "ku9", "rtp2httpd")

    def __init__(
        self,
        cfg: dict,
        common_config: dict,
        area_codes: dict,
        db: Optional[IPTVDatabase] = None,
    ):
        self.area_codes = area_codes
        self.db = db or get_database(common_config)
        self.playlist_dir = common_config.get("playlist_dir", "playlist")
        self.sort_file_name = common_config.get("sort_file_name")
        self.url_tvg = cfg.get("url_tvg", False)
        self.logo_base = cfg.get("logo_base", "")
        self.udpxy_base_url = cfg.get("udpxy_base_url", "")
        self.exclude_channel_list_public = cfg.get("exclude_channel_list_public", [])
        self.exclude_channel_list_private = cfg.get("exclude_channel_list_private", [])

    def generate_unused_multicast_m3u(self, area: str):
        used = []
        noUse = []
        area_code = self.area_codes.get(area, "")
        if not area_code:
            raise ValueError("[Generator] 'area' not valid.")

        data = self.db.load_raw_channels(active_only=True)
        for channel in data:
            url = str(channel.get("ChannelURL", "")).replace("igmp://", "")
            matches = re.findall(r"\b(?:\d{1,3}\.){3}(\d{1,3})\b", url)
            if matches:
                used.append(int(matches[0]))
        for i in range(0, 256):
            if i not in used:
                noUse.append(i)

        unused_multicast_file_path = (
            Path(self.playlist_dir) / f"multicast-unused-{area}.m3u"
        )
        unused_multicast_file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(unused_multicast_file_path, "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n")
            for ch in noUse:
                extinf = f"#EXTINF:-1 "
                extinf += f",{ch}"
                f.write(
                    f"{extinf}\n{self.udpxy_base_url.format(f'rtp/239.253.{area_code}.{ch}:8000')}\n"
                )

        print(
            f"Unused multicast addresses have been saved to {unused_multicast_file_path}"
        )

    @staticmethod
    def _apply_rtsp_prefix(url: str, prefix: str) -> str:
        if not url or not prefix:
            return url
        if url.startswith("rtsp://"):
            return prefix + url[len("rtsp://") :]
        return url

    @staticmethod
    def _format_catchup_for_player(catchup: str, player_format: str) -> str:
        if not catchup:
            return ""
        if player_format == "ku9":
            return catchup.replace(":utc", "|UTC")
        if player_format == "rtp2httpd":
            out = catchup.replace(":utc", "")
            out = re.sub(
                r"(\$\{\(e\)yyyyMMddHHmmss\}GMT)",
                r"\1&r2h-seek-offset=-28800",
                out,
            )
            return out
        return catchup

    def generate_profile(self, profile: dict) -> dict:
        stream_type = profile.get("stream_type", "unicast")
        area = profile.get("area", "taian")
        player_format = profile.get("player_format", "aptv")
        if player_format == "standard":
            player_format = "aptv"
        output_template = profile.get("output_filename") or f"{profile['name']}.m3u"

        areas = (
            sorted(self.area_codes.keys())
            if (stream_type == "multicast" and area == "all")
            else [area]
        )
        formats = (
            list(self.PLAYER_FORMATS)
            if player_format == "all"
            else [player_format]
        )

        multi_area = len(areas) > 1
        multi_fmt = len(formats) > 1

        generated_files: list[dict] = []
        for city in areas:
            for fmt in formats:
                fname = output_template
                has_area_ph = "{area}" in fname
                has_fmt_ph = "{format}" in fname
                if has_area_ph:
                    fname = fname.replace("{area}", city)
                if has_fmt_ph:
                    fname = fname.replace("{format}", fmt)

                stem = fname[:-4] if fname.endswith(".m3u") else fname
                if multi_area and not has_area_ph:
                    stem = f"{stem}-{city}"
                if multi_fmt and not has_fmt_ph:
                    stem = f"{stem}-{fmt}"
                fname = f"{stem}.m3u"

                variant = dict(profile)
                variant["area"] = city
                variant["player_format"] = fmt
                variant["output_filename"] = fname
                generated_files.append(self._generate_single_profile(variant))

        if len(generated_files) == 1:
            result = generated_files[0]
            result["file_count"] = 1
            return result

        channel_count = generated_files[0]["channel_count"] if generated_files else 0
        return {
            "name": profile["name"],
            "area": area,
            "player_format": player_format,
            "output_filename": output_template,
            "file_count": len(generated_files),
            "channel_count": channel_count,
            "files": generated_files,
        }

    def _generate_single_profile(self, profile: dict) -> dict:
        stream_type = profile.get("stream_type", "unicast")
        area = profile.get("area", "taian")
        player_format = profile.get("player_format", "standard")
        enable_catchup = bool(profile.get("enable_catchup", True))
        keep_unicast_query = bool(profile.get("keep_unicast_query", False))
        exclude_ids = {str(x).strip() for x in (profile.get("exclude_ids") or [])}
        udpxy_template = profile.get("udpxy_base_url") or self.udpxy_base_url
        live_prefix = profile.get("live_rtsp_prefix") or ""
        catchup_prefix = profile.get("catchup_rtsp_prefix") or ""
        output_filename = profile.get("output_filename") or f"{profile['name']}.m3u"

        area_code = self.area_codes.get(area, "")
        if stream_type == "multicast" and not area_code:
            raise ValueError(f"[Generator] 'area' '{area}' not valid.")

        channels = self.load_channels()
        channels = self.sort_channels(channels)
        tvg_engine = self._get_tvg_engine()
        group_engine = self._get_group_engine()

        output_path = Path(self.playlist_dir) / output_filename
        output_path.parent.mkdir(parents=True, exist_ok=True)

        header_attr = "x-tvg-url" if player_format == "rtp2httpd" else "url-tvg"
        written = 0
        web_progress = os.environ.get("IPTV_WEB_PROGRESS") == "1"
        total = len(channels)
        label = f"生成 {profile['name']}"
        if web_progress and total > 0:
            print(f"@@PROGRESS@@ 0/{total} {label}", flush=True)

        with output_path.open("w", encoding="utf-8") as fp:
            fp.write(f'#EXTM3U {header_attr}="{self.url_tvg}"\n')

            for idx, ch in enumerate(channels, start=1):
                if web_progress and (idx == total or idx % 10 == 0):
                    print(f"@@PROGRESS@@ {idx}/{total} {label}", flush=True)

                tvg_id = str(ch.get("tvg_id") or "").strip()
                if tvg_id and tvg_id in exclude_ids:
                    continue

                tvg_name = self._resolve_tvg_name(ch, tvg_engine)
                tvg_logo = f"{self.logo_base}{tvg_name}.png"
                group_title = (
                    group_engine.apply(
                        tvg_name, ch.get("ChannelName", ""), tvg_id
                    )
                    if group_engine is not None
                    else ch.get("group_title", "")
                )

                if stream_type == "unicast":
                    if keep_unicast_query:
                        raw_uni = ch.get("uni_live_full") or ch.get("uni_live", "")
                    else:
                        raw_uni = (ch.get("uni_live") or "").split("?", 1)[0]
                    url = self._apply_rtsp_prefix(raw_uni, live_prefix)
                else:
                    from helpers.playlist import replace_third_ip_byte

                    mul_live = ch.get("mul_live", "")
                    if not mul_live:
                        continue
                    replaced = replace_third_ip_byte(mul_live, area_code).replace(
                        "rtp://", "rtp/"
                    )
                    url = udpxy_template.format(replaced)

                if not url:
                    continue

                extinf = (
                    f"#EXTINF:-1 "
                    f'tvg-name="{tvg_name}" '
                    f'group-title="{group_title}" '
                    f'tvg-logo="{tvg_logo}" '
                )

                if keep_unicast_query:
                    raw_catchup = ch.get("uni_playback_auth") or ch.get(
                        "uni_playback", ""
                    )
                else:
                    raw_catchup = ch.get("uni_playback", "")
                if enable_catchup and raw_catchup:
                    catchup_url = self._apply_rtsp_prefix(raw_catchup, catchup_prefix)
                    catchup_url = self._format_catchup_for_player(
                        catchup_url, player_format
                    )
                    extinf += f'catchup="default" catchup-source="{catchup_url}"'

                extinf += f", {tvg_name}"
                fp.write(f"{extinf}\n{url}\n")
                written += 1

        print(
            f"[Generator] Profile '{profile['name']}' saved {written} channels to {output_path}."
        )
        return {
            "name": profile["name"],
            "output_filename": output_filename,
            "output_path": str(output_path),
            "channel_count": written,
        }

    def generate_all_profiles(self) -> list[dict]:
        profiles = self.db.list_m3u_profiles(enabled_only=True)
        results = []
        for profile in profiles:
            results.append(self.generate_profile(profile))
        return results

    def generate_playlist(
        self, area: str = "", mode: str = "", filter: bool = False
    ) -> None:
        if not area or not mode:
            raise ValueError(
                "[Generator] 'area' and 'mode' must be provided and valid."
            )
        channels = self.load_channels()
        channels = self.sort_channels(channels)

        area_code = self.area_codes.get(area, "")
        if not area_code:
            raise ValueError("[Generator] 'area' not valid.")

        web_progress = os.environ.get("IPTV_WEB_PROGRESS") == "1"
        tvg_engine = self._get_tvg_engine()
        group_engine = self._get_group_engine()
        for playlist_type in ["uni", "mul"]:
            prefix = {"uni": "unicast", "mul": "multicast"}[playlist_type]
            infix = "-private" if mode == "private" else "-public"
            suffix = "-filtered" if filter else ""
            output_file = f"{self.playlist_dir}/{prefix}{infix}{suffix}-{area}.m3u"
            total = len(channels)
            label = "生成单播 M3U" if playlist_type == "uni" else "生成组播 M3U"
            if web_progress and total > 0:
                print(f"@@PROGRESS@@ 0/{total} {label}", flush=True)

            with Path(output_file).open("w", encoding="utf-8") as fp:
                fp.write(f'#EXTM3U url-tvg="{self.url_tvg}" \n')

                for idx, ch in enumerate(
                    tqdm(
                        channels,
                        desc=f"[Generator] Processing {playlist_type} playlist",
                        unit="channel",
                        disable=web_progress,
                    ),
                    start=1,
                ):
                    if web_progress and (idx == total or idx % 10 == 0):
                        print(f"@@PROGRESS@@ {idx}/{total} {label}", flush=True)
                    tvg_name = self._resolve_tvg_name(ch, tvg_engine)
                    if not self.filter_channel(ch, mode, filter, tvg_name=tvg_name):
                        continue

                    tvg_logo = f"{self.logo_base}{tvg_name}.png"
                    group_title = (
                        group_engine.apply(
                            tvg_name, ch.get("ChannelName", ""), ch.get("tvg_id", "")
                        )
                        if group_engine is not None
                        else ch.get("group_title", "")
                    )
                    catchup = ch.get("uni_playback")

                    if playlist_type == "uni":
                        url = ch.get("uni_live", "")
                    else:
                        from helpers.playlist import replace_third_ip_byte

                        url = f"{self.udpxy_base_url.format(replace_third_ip_byte(ch.get('mul_live', ''), area_code).replace('rtp://', 'rtp/'))}"

                    if not url:
                        continue

                    extinf = (
                        f"#EXTINF:-1 "
                        f'tvg-name="{tvg_name}" '
                        f'group-title="{group_title}" '
                        f'tvg-logo="{tvg_logo}" '
                    )

                    if catchup and playlist_type == "uni":
                        extinf += f'catchup="default" catchup-source="{catchup}"'

                    extinf += f", {tvg_name}"
                    fp.write(f"{extinf}\n{url}\n")

            print(
                f"[Generator] The {playlist_type} playlist has been saved to {output_file}."
            )

    @classmethod
    def normalize_tvg_name(cls, tvg_name: str) -> str:
        match = re.fullmatch(r"(CCTV(\d{1,2}))(.+)", tvg_name)
        if not match:
            return tvg_name

        channel_number = int(match.group(2))
        suffix = match.group(3)
        if not 1 <= channel_number <= 17 or suffix in cls.CCTV_VARIANT_SUFFIXES:
            return tvg_name

        return match.group(1)

    def load_channels(self) -> list[dict]:
        return self.db.load_formatted_channels(active_only=True)

    @staticmethod
    def channel_sort_key(name: str) -> str:
        normalized = unicodedata.normalize("NFKC", str(name or ""))
        return re.sub(r"\s+", "", normalized)

    def _get_tvg_engine(self) -> Optional[TvgNameRuleEngine]:
        saved_rules = self.db.get_setting("tvg_name_rules")
        if saved_rules is None:
            return None
        return TvgNameRuleEngine(saved_rules)

    def _get_group_engine(self) -> Optional[GroupRuleEngine]:
        saved_rules = self.db.get_setting("group_rules")
        if saved_rules is None:
            return None
        return GroupRuleEngine(saved_rules)

    def _resolve_tvg_name(
        self, ch: dict, tvg_engine: Optional[TvgNameRuleEngine]
    ) -> str:
        if tvg_engine is not None and ch.get("ChannelName"):
            return tvg_engine.apply(
                ch.get("ChannelName", ""), ch.get("tvg_id", "")
            )
        if ch.get("tvg_name"):
            return self.normalize_tvg_name(ch.get("tvg_name", ""))
        return self.normalize_tvg_name(ch.get("ChannelName", ""))

    def sort_channels(self, channels: list[dict]) -> list[dict]:
        order_list = self.db.get_sort_order()
        if not order_list and self.sort_file_name and Path(self.sort_file_name).exists():
            with Path(self.sort_file_name).open("r", encoding="utf-8") as fp:
                order_list = [
                    line.strip()
                    for line in fp
                    if line.strip() and not line.strip().startswith("#")
                ]
        if not order_list:
            return channels

        tvg_engine = self._get_tvg_engine()
        by_tvg: dict[str, list[int]] = {}
        by_name: dict[str, list[int]] = {}

        for idx, ch in enumerate(channels):
            tvg_name = self._resolve_tvg_name(ch, tvg_engine)
            tvg_key = self.channel_sort_key(tvg_name)
            name_key = self.channel_sort_key(ch.get("ChannelName", ""))
            if tvg_key:
                by_tvg.setdefault(tvg_key, []).append(idx)
            if name_key:
                by_name.setdefault(name_key, []).append(idx)

        used: set[int] = set()
        ordered_channels: list[dict] = []

        for rule_name in order_list:
            key = self.channel_sort_key(rule_name)
            matched_indices = by_tvg.get(key) or by_name.get(key) or []
            for idx in matched_indices:
                if idx not in used:
                    used.add(idx)
                    ordered_channels.append(channels[idx])

        remaining_channels = [
            ch for idx, ch in enumerate(channels) if idx not in used
        ]

        high_channels = [
            ch for ch in remaining_channels if "高清" in ch.get("ChannelName", "")
        ]
        low_channels = [
            ch for ch in remaining_channels if "高清" not in ch.get("ChannelName", "")
        ]

        return ordered_channels + high_channels + low_channels

    def filter_channel(
        self,
        ch: dict,
        mode: str,
        filter: bool,
        tvg_name: Optional[str] = None,
    ) -> bool:
        if not filter:
            return True

        resolved_tvg = (
            tvg_name
            if tvg_name is not None
            else self._resolve_tvg_name(ch, self._get_tvg_engine())
        )

        if mode == "private" and resolved_tvg in self.exclude_channel_list_private:
            return False

        if mode == "public" and resolved_tvg in self.exclude_channel_list_public:
            return False

        return True
