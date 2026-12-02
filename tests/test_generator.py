import tempfile
import unittest
from pathlib import Path

from modules.generator import M3UPlaylistGenerator


class GeneratorSortTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.sort_path = Path(self.temp_dir.name) / "channel_sort"
        self.sort_path.write_text(
            "CCTV7国防军事\nCCTV8电视剧\n",
            encoding="utf-8",
        )
        self.generator = M3UPlaylistGenerator(
            cfg={},
            common_config={
                "data_dir": self.temp_dir.name,
                "playlist_dir": self.temp_dir.name,
                "raw_file_name": "raw.json",
                "formatted_file_name": "iptv.json",
                "sort_file_name": str(self.sort_path),
            },
            area_codes={},
        )

    def test_sort_ignores_spaces_in_channel_name(self):
        channels = [
            {"ChannelName": "CCTV8电视剧"},
            {"ChannelName": "CCTV7 国防军事"},
        ]

        result = self.generator.sort_channels(channels)

        self.assertEqual(
            [item["ChannelName"] for item in result],
            ["CCTV7 国防军事", "CCTV8电视剧"],
        )

    def test_sort_normalizes_full_width_characters(self):
        channels = [
            {"ChannelName": "CCTV8电视剧"},
            {"ChannelName": "CCTV７ 国防军事"},
        ]

        result = self.generator.sort_channels(channels)

        self.assertEqual(result[0]["ChannelName"], "CCTV７ 国防军事")

    def test_sort_matches_processed_tvg_name(self):
        self.generator.db.set_setting(
            "tvg_name_rules",
            'strip: 超高清, 高清, " "\nregex: ^(CCTV(?:1[0-7]|[1-9]))(?!\\d|\\+|$|K$|欧洲$|美洲$).+$ => \\1\n',
        )
        self.generator.db.replace_sort_rules(
            [("央视", "CCTV1"), ("4K", "北京卫视4K")]
        )
        channels = [
            {"ChannelName": "北京卫视4K超高清", "tvg_id": "190"},
            {"ChannelName": "CCTV1综合", "tvg_id": "1"},
        ]

        result = self.generator.sort_channels(channels)
        self.assertEqual(
            [ch["ChannelName"] for ch in result],
            ["CCTV1综合", "北京卫视4K超高清"],
        )

    def test_filter_channel_matches_tvg_name(self):
        self.generator.exclude_channel_list_private = ["优购物", "CCTV16"]
        self.assertFalse(
            self.generator.filter_channel(
                {"ChannelName": "优购物标清", "tvg_id": "50"},
                mode="private",
                filter=True,
                tvg_name="优购物",
            )
        )
        self.assertTrue(
            self.generator.filter_channel(
                {"ChannelName": "CCTV16 4K超高清", "tvg_id": "97"},
                mode="private",
                filter=True,
                tvg_name="CCTV16超高清",
            )
        )

    def test_profile_keep_unicast_query_option(self):
        self.generator.db.save_formatted_channels(
            [
                {
                    "ChannelID": "ch-1",
                    "ChannelName": "CCTV1高清",
                    "tvg_id": "1",
                    "tvg_name": "CCTV1",
                    "group_title": "央视",
                    "mul_live": "rtp://239.253.249.1:8000",
                    "uni_live": "rtsp://112.245.125.48:1554/iptv/ch1.sdp",
                    "uni_live_full": "rtsp://112.245.125.48:1554/iptv/ch1.sdp?life=86400000&crypt=abc",
                    "uni_playback": "rtsp://112.245.125.48:1554/iptv/Tvod/iptv/001/001/ch1.rsc?tvdr=${(b)yyyyMMddHHmmss:utc}GMT-${(e)yyyyMMddHHmmss:utc}GMT",
                    "uni_playback_auth": "rtsp://124.132.240.33/live/ch1.mpg?AuthInfo=xyz&utcprogrambegin=${(b)yyyyMMddHHmmss:utc}&utcprogramend=${(e)yyyyMMddHHmmss:utc}",
                }
            ]
        )

        bare_profile = self.generator.db.save_m3u_profile(
            {
                "name": "uni-bare",
                "stream_type": "unicast",
                "output_filename": "uni-bare.m3u",
                "keep_unicast_query": False,
                "enable_catchup": True,
                "live_rtsp_prefix": "http://proxy.local/rtsp/",
                "catchup_rtsp_prefix": "http://proxy.local/rtsp/",
            }
        )
        full_profile = self.generator.db.save_m3u_profile(
            {
                "name": "uni-full",
                "stream_type": "unicast",
                "output_filename": "uni-full.m3u",
                "keep_unicast_query": True,
                "enable_catchup": True,
                "live_rtsp_prefix": "http://proxy.local/rtsp/",
                "catchup_rtsp_prefix": "http://proxy.local/rtsp/",
            }
        )

        self.assertFalse(bare_profile["keep_unicast_query"])
        self.assertTrue(full_profile["keep_unicast_query"])

        bare_res = self.generator.generate_profile(bare_profile)
        full_res = self.generator.generate_profile(full_profile)

        bare_text = Path(bare_res["output_path"]).read_text(encoding="utf-8")
        full_text = Path(full_res["output_path"]).read_text(encoding="utf-8")

        self.assertIn("http://proxy.local/rtsp/112.245.125.48:1554/iptv/ch1.sdp\n", bare_text)
        self.assertNotIn("life=86400000", bare_text)
        self.assertIn(
            'catchup-source="http://proxy.local/rtsp/112.245.125.48:1554/iptv/Tvod/iptv/001/001/ch1.rsc?tvdr=${(b)yyyyMMddHHmmss:utc}GMT-${(e)yyyyMMddHHmmss:utc}GMT"',
            bare_text,
        )
        self.assertIn(
            "http://proxy.local/rtsp/112.245.125.48:1554/iptv/ch1.sdp?life=86400000&crypt=abc\n",
            full_text,
        )
        self.assertIn(
            'catchup-source="http://proxy.local/rtsp/124.132.240.33/live/ch1.mpg?AuthInfo=xyz&utcprogrambegin=${(b)yyyyMMddHHmmss:utc}&utcprogramend=${(e)yyyyMMddHHmmss:utc}"',
            full_text,
        )


if __name__ == "__main__":
    unittest.main()
