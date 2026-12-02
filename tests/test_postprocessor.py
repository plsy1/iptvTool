import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from modules.db import IPTVDatabase
from modules.postprocessor import PostProcessor


class PostProcessorTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db = IPTVDatabase(Path(self.temp_dir.name) / "iptv.db")
        self.processor = PostProcessor(
            {
                "workers": 1,
                "playback_minutes_ago": 30,
                "playback_hosts": ["112.245.125.36"],
                "process_channel_keywords": [],
            },
            {
                "data_dir": self.temp_dir.name,
                "db_file_name": "iptv.db",
            },
            db=self.db,
        )

    @patch("modules.postprocessor.test_ffmpeg_rtsp")
    def test_rebuilds_missing_playback_from_live_url(self, probe):
        probe.side_effect = lambda url: "112.245.125.36" in url
        channel = {
            "ChannelName": "测试频道",
            "uni_live": (
                "rtsp://112.245.125.70:1554/iptv/import/Tvod/"
                "iptv/001/001/ch123.rsc/92742_Uni.sdp"
            ),
            "uni_playback": "",
        }

        result = self.processor.find_playback(channel, 7)

        self.assertEqual(
            result["uni_playback"],
            (
                "rtsp://112.245.125.36:1554/iptv/Tvod/iptv/"
                "001/001/ch123.rsc?tvdr="
                "${(b)yyyyMMddHHmmss:utc}GMT-"
                "${(e)yyyyMMddHHmmss:utc}GMT"
            ),
        )


class PostProcessorDiffTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db = IPTVDatabase(Path(self.temp_dir.name) / "iptv.db")
        self.processor = PostProcessor(
            {},
            {
                "data_dir": self.temp_dir.name,
                "db_file_name": "iptv.db",
            },
            db=self.db,
        )

    def test_detects_added_removed_renamed_and_ignores_id_swap(self):
        self.db.replace_baseline(
            [
                ("ch1", "CCTV1综合"),
                ("ch2", "CCTV5体育赛事"),
                ("ch3", "CGTN英语"),
                ("ch4", "新动漫标清"),
                ("ch5", "新动漫标清"),
            ]
        )
        self.db.save_raw_channels(
            [
                {"ChannelID": "ch1", "ChannelName": "CCTV1综合"},
                {"ChannelID": "ch2", "ChannelName": "CCTV5 体育赛事"},
                {"ChannelID": "ch99", "ChannelName": "CGTN英语"},
                {"ChannelID": "ch6", "ChannelName": "CCTV16奥林匹克"},
            ]
        )

        self.processor.diff()

        changes = self.db.list_channel_changes()
        self.assertEqual(len(changes), 1)
        summary = changes[0]["summary"]
        self.assertIn("上线频道: CCTV16奥林匹克", summary)
        self.assertIn("下线频道: 新动漫标清", summary)
        self.assertIn("改名频道: CCTV5体育赛事 -> CCTV5 体育赛事", summary)
        self.assertNotIn("CGTN英语", summary)

        # Second run with no changes should not add another record.
        self.processor.diff()
        self.assertEqual(len(self.db.list_channel_changes()), 1)

    def test_initial_diff_populates_baseline_and_exports_markdown(self):
        self.db.save_raw_channels(
            [
                {"ChannelID": "ch1", "ChannelName": "CCTV1综合"},
                {"ChannelID": "ch2", "ChannelName": "新频道"},
            ]
        )

        self.processor.diff()

        baseline = self.db.get_baseline_entries()
        self.assertEqual(baseline, [("ch1", "CCTV1综合"), ("ch2", "新频道")])
        md = self.db.export_channel_changes_markdown()
        self.assertIn("上线频道: CCTV1综合, 新频道", md)


if __name__ == "__main__":
    unittest.main()
