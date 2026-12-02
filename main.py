import argparse
import os
from pathlib import Path
from modules.config import Config
from modules.generator import M3UPlaylistGenerator
from modules.scraper import Scraper
from modules.formatter import Formatter
from modules.postprocessor import PostProcessor

cfg = Config()
common_config = cfg.get_common_config()

Path(common_config.get("data_dir")).mkdir(parents=True, exist_ok=True)
Path(common_config.get("playlist_dir")).mkdir(parents=True, exist_ok=True)


def fetch():
    scraper_config = cfg.get_scraper_config()
    client = Scraper(cfg=scraper_config, common_config=common_config)
    client.run()


def format():
    formatter_config = cfg.formatter
    formatter = Formatter(
        cfg=formatter_config,
        common_config=common_config,
    )
    formatter.run()


def generate(mode="private", area="", filter=True, profile=None, all_profiles=False):
    generator_config = cfg.get_generator_config()
    area_codes = cfg.get_area_codes()
    generator = M3UPlaylistGenerator(
        cfg=generator_config, common_config=common_config, area_codes=area_codes
    )
    if all_profiles:
        generator.generate_all_profiles()
        return
    if profile:
        record = cfg.db.get_m3u_profile(profile)
        if record is None:
            raise ValueError(f"M3U profile not found: {profile}")
        generator.generate_profile(record)
        return
    generator.generate_playlist(mode=mode, area=area, filter=filter)


def generate_unused(area):
    generator_config = cfg.get_generator_config()
    area_codes = cfg.get_area_codes()
    generator = M3UPlaylistGenerator(
        cfg=generator_config, common_config=common_config, area_codes=area_codes
    )
    generator.generate_unused_multicast_m3u(area=area)


def playback():
    post_processor_config = cfg.get_post_processor_config()
    post_processor = PostProcessor(
        cfg=post_processor_config,
        common_config=common_config,
    )
    post_processor.process_playback()


def diff():
    post_processor_config = cfg.get_post_processor_config()
    post_processor = PostProcessor(
        cfg=post_processor_config, common_config=common_config
    )
    post_processor.diff()


def auth():
    post_processor_config = cfg.get_post_processor_config()
    post_processor = PostProcessor(
        cfg=post_processor_config, common_config=common_config
    )
    post_processor.if_auth()


def process_all():
    fetch()
    format()
    playback()


def process_auto():
    sched = cfg.get_section("scheduler")
    fetch()
    format()
    if sched.get("run_playback", True):
        playback()
    if sched.get("run_diff", True):
        diff()
    if sched.get("generate_all_profiles", True):
        generate(all_profiles=True)


def serve_web(host="0.0.0.0", port=8000, reload=False):
    import uvicorn

    uvicorn.run(
        "web.app:app",
        host=host,
        port=port,
        reload=reload,
    )


def main():
    parser = argparse.ArgumentParser(description="IPTV processing CLI")

    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("fetch", help="Fetch raw data")
    subparsers.add_parser("format", help="Format raw data into iptv.json")

    generate_parser = subparsers.add_parser("generate", help="Generate M3U playlist")
    generate_parser.add_argument("--mode", type=str, default="private")
    generate_parser.add_argument("--area", type=str, default="")
    generate_parser.add_argument("--filter", type=bool, default=True)
    generate_parser.add_argument("--profile", type=str, default=None)
    generate_parser.add_argument("--all-profiles", action="store_true")

    unused_parser = subparsers.add_parser(
        "generate_unused", help="Generate unused multicast M3U"
    )
    unused_parser.add_argument("--area", type=str, required=True)

    subparsers.add_parser("playback", help="Process playback data")
    subparsers.add_parser("diff", help="Perform diff operation")
    subparsers.add_parser("check", help="Check if auth is required")

    subparsers.add_parser(
        "all",
        help="Run fetch, format and playback in sequence",
    )
    subparsers.add_parser(
        "auto",
        help="Run scheduled auto-update pipeline",
    )

    web_parser = subparsers.add_parser(
        "web",
        help="Start the WebUI server",
    )
    web_parser.add_argument(
        "--host",
        default=os.environ.get("IPTV_WEB_HOST", "0.0.0.0"),
        help="Bind host (default: 0.0.0.0)",
    )
    web_parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("IPTV_WEB_PORT", "8000")),
        help="Bind port (default: 8000)",
    )
    web_parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development",
    )

    args = parser.parse_args()

    if args.command == "fetch":
        fetch()
    elif args.command == "format":
        format()
    elif args.command == "generate":
        generate(
            mode=args.mode,
            area=args.area,
            filter=args.filter,
            profile=args.profile,
            all_profiles=args.all_profiles,
        )
    elif args.command == "generate_unused":
        generate_unused(args.area)
    elif args.command == "playback":
        playback()
    elif args.command == "diff":
        diff()
    elif args.command == "check":
        auth()
    elif args.command == "all":
        process_all()
    elif args.command == "auto":
        process_auto()
    elif args.command == "web":
        serve_web(host=args.host, port=args.port, reload=args.reload)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
