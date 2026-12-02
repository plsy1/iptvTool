from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from modules.db import IPTVDatabase

DEFAULT_COMMON_CONFIG: dict[str, str] = {
    "data_dir": "data",
    "db_file_name": "iptv.db",
    "playlist_dir": "playlist",
}

DEFAULT_CONFIGS: dict[str, dict[str, Any]] = {
    "scraper": {
        "eas_ip": "",
        "eas_port": "8080",
        "user_id": "",
        "stb_id": "",
        "mac": "",
        "custom_str": "CTC",
        "encrypt_key": "",
    },
    "generator": {
        "url_tvg": "",
        "logo_base": "",
        "udpxy_base_url": "http://192.168.0.1:5140/{}",
    },
    "postprocessor": {
        "workers": 12,
        "playback_offset": 7,
        "playback_minutes_ago": 30,
        "auth_test_channel_name": "游戏风云",
        "process_channel_keywords": [],
        "playback_hosts": [],
    },
    "formatter": {
        "workers": 12,
        "timeshift": "${(b)yyyyMMddHHmmss:utc}GMT-${(e)yyyyMMddHHmmss:utc}GMT",
    },
    "scheduler": {
        "enabled": False,
        "interval_hours": 6,
        "run_playback": True,
        "run_diff": True,
        "generate_all_profiles": True,
    },
    "area_codes": {
        "laiwu": 222,
        "rizhao": 224,
        "zaozhuang": 226,
        "liaocheng": 228,
        "weihai": 230,
        "dongying": 232,
        "binzhou": 234,
        "heze": 236,
        "linyi": 238,
        "taian": 240,
        "jinan": 242,
        "jining": 244,
        "weifang": 246,
        "yantai": 248,
        "dezhou": 250,
        "zibo": 252,
        "qingdao": 254,
    },
}


class Config:
    """Loads and saves application configs from SQLite settings table."""

    def __init__(
        self,
        base_dir: str | Path | None = None,
        db: IPTVDatabase | None = None,
    ) -> None:
        self.common_config = dict(DEFAULT_COMMON_CONFIG)
        if db is not None:
            self.db = db
        else:
            data_dir = Path(self.common_config["data_dir"])
            if base_dir is not None and not data_dir.is_absolute():
                data_dir = Path(base_dir) / data_dir
            self.db = IPTVDatabase(data_dir / self.common_config["db_file_name"])

        self.area_codes = copy.deepcopy(DEFAULT_CONFIGS["area_codes"])
        self.generator_config = self.get_section("generator")
        self.scraper_config = self.get_section("scraper")
        self.formatter = self.get_section("formatter")
        self.post_processor_config = self.get_section("postprocessor")

    def get_section(self, name: str) -> dict[str, Any]:
        default = copy.deepcopy(DEFAULT_CONFIGS.get(name, {}))
        raw = self.db.get_setting(f"config:{name}")
        if not raw:
            return default
        try:
            loaded = json.loads(raw)
        except json.JSONDecodeError:
            return default
        if not isinstance(loaded, dict):
            return default
        return loaded

    def save_section(self, name: str, data: dict[str, Any]) -> dict[str, Any]:
        if name not in DEFAULT_CONFIGS:
            raise KeyError(f"Unknown config section: {name}")
        self.db.set_setting(f"config:{name}", json.dumps(data, ensure_ascii=False))
        return data

    def get_area_codes(self) -> dict[str, Any]:
        return self.area_codes

    def get_generator_config(self) -> dict[str, Any]:
        return self.generator_config

    def get_scraper_config(self) -> dict[str, Any]:
        return self.scraper_config

    def get_formatter_config(self) -> dict[str, Any]:
        return self.formatter

    def get_post_processor_config(self) -> dict[str, Any]:
        return self.post_processor_config

    def get_common_config(self) -> dict[str, str]:
        return self.common_config
