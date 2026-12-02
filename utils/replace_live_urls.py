import argparse
import json
import re
from pathlib import Path


def extract_rtsp_url(value: str) -> str:
    match = re.search(r"rtsp://\S+", value)
    return match.group(0) if match else ""


def build_live_url_map(raw_path: Path) -> dict[str, tuple[str, str]]:
    channels = json.loads(raw_path.read_text(encoding="utf-8"))
    live_urls: dict[str, tuple[str, str]] = {}

    for channel in channels:
        url = channel.get("TimeShiftURL", "")
        source = "TimeShiftURL"

        if not url:
            url = extract_rtsp_url(channel.get("ChannelSDP", ""))
            source = "ChannelSDP"

        media_id = re.search(r"(ch\d+)", url)
        if media_id:
            live_urls[media_id.group(1)] = (url, source)

    return live_urls


def replace_live_urls(raw_path: Path, playlist_path: Path) -> tuple[int, int, int]:
    live_urls = build_live_url_map(raw_path)
    lines = playlist_path.read_text(encoding="utf-8").splitlines()
    timeshift_count = 0
    sdp_count = 0
    missing_count = 0

    for index, line in enumerate(lines):
        if not line.startswith("rtsp://"):
            continue

        media_id = re.search(r"(ch\d+)", line)
        replacement = live_urls.get(media_id.group(1)) if media_id else None
        if not replacement:
            missing_count += 1
            continue

        lines[index], source = replacement
        if source == "TimeShiftURL":
            timeshift_count += 1
        else:
            sdp_count += 1

    playlist_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return timeshift_count, sdp_count, missing_count


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Replace generated unicast URLs with authenticated IPTV entry URLs."
    )
    parser.add_argument("raw_json", type=Path)
    parser.add_argument("playlist", type=Path)
    args = parser.parse_args()

    timeshift_count, sdp_count, missing_count = replace_live_urls(
        args.raw_json, args.playlist
    )
    print(
        "[replace-live-urls] Replaced live URLs: "
        f"TimeShiftURL={timeshift_count}, ChannelSDP fallback={sdp_count}, "
        f"missing={missing_count}"
    )

    if missing_count:
        raise SystemExit("[replace-live-urls] Some live URLs could not be replaced.")


if __name__ == "__main__":
    main()
