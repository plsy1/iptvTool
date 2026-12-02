import tempfile
import unittest
from unittest.mock import patch

from modules.formatter import Formatter


class FormatterTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.formatter = Formatter(
            {
                "workers": 1,
                "timeshift": (
                    "${(b)yyyyMMddHHmmss:utc}GMT-"
                    "${(e)yyyyMMddHHmmss:utc}GMT"
                ),
            },
            {
                "data_dir": self.temp_dir.name,
                "raw_file_name": "raw.json",
                "formatted_file_name": "iptv.json",
            },
        )

    def test_channel_without_urls_is_kept(self):
        record, warning = self.formatter._process_channel(
            {
                "ChannelID": "channel-1",
                "ChannelName": "测试频道",
                "UserChannelID": "1",
            }
        )

        self.assertEqual(record["ChannelID"], "channel-1")
        self.assertEqual(record["mul_live"], "")
        self.assertEqual(record["uni_live"], "")
        self.assertEqual(record["uni_playback"], "")
        self.assertIn("no RTSP source", warning)

    @patch("utils.ffmpeg.get_rtsp_redirect_chain")
    def test_uses_final_redirect_and_builds_playback(self, redirects):
        redirects.return_value = [
            "rtsp://first.example:1554/intermediate",
            (
                "rtsp://112.245.125.70:1554/iptv/import/Tvod/"
                "iptv/001/001/ch123.rsc/92742_Uni.sdp"
                "?userid=test"
            ),
        ]

        record, warning = self.formatter._process_channel(
            {
                "ChannelID": "channel-1",
                "ChannelName": "测试频道",
                "UserChannelID": "1",
                "ChannelURL": "igmp://239.1.1.1:8000",
                "ChannelSDP": (
                    "igmp://239.1.1.1:8000|"
                    "rtsp://124.132.240.33/live/ch123.sdp?auth=test"
                ),
            }
        )

        self.assertIsNone(warning)
        self.assertEqual(record["mul_live"], "rtp://239.1.1.1:8000")
        self.assertEqual(
            record["uni_live"],
            (
                "rtsp://112.245.125.70:1554/iptv/import/Tvod/"
                "iptv/001/001/ch123.rsc/92742_Uni.sdp"
            ),
        )
        self.assertEqual(
            record["uni_live_full"],
            (
                "rtsp://112.245.125.70:1554/iptv/import/Tvod/"
                "iptv/001/001/ch123.rsc/92742_Uni.sdp"
                "?userid=test"
            ),
        )
        self.assertEqual(
            record["uni_playback"],
            (
                "rtsp://112.245.125.70:1554/iptv/Tvod/iptv/"
                "001/001/ch123.rsc?tvdr="
                "${(b)yyyyMMddHHmmss:utc}GMT-"
                "${(e)yyyyMMddHHmmss:utc}GMT"
            ),
        )
        self.assertEqual(
            record["uni_playback_auth"],
            (
                "rtsp://124.132.240.33/live/ch123.mpg?auth=test"
                "&utcprogrambegin=${(b)yyyyMMddHHmmss:utc}"
                "&utcprogramend=${(e)yyyyMMddHHmmss:utc}"
            ),
        )

    @patch("utils.ffmpeg.get_rtsp_redirect_chain", return_value=[])
    def test_channel_is_kept_when_redirect_fails(self, _redirects):
        record, warning = self.formatter._process_channel(
            {
                "ChannelID": "channel-1",
                "ChannelName": "测试频道",
                "UserChannelID": "1",
                "ChannelURL": "http://example.test/live",
                "ChannelSDP": "rtsp://124.132.240.33/live/ch123.sdp",
            }
        )

        self.assertEqual(record["mul_live"], "http://example.test/live")
        self.assertEqual(record["uni_live"], "")
        self.assertEqual(record["uni_playback"], "")
        self.assertIn("no final redirect", warning)


if __name__ == "__main__":
    unittest.main()
