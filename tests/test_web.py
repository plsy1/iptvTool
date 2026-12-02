import json
import tempfile
import time
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from modules.db import IPTVDatabase
from web.app import create_app
from web.tasks import TaskManager, build_cli_args


class CliArgsBuilderTest(unittest.TestCase):
    def test_rejects_unknown_command(self):
        with self.assertRaises(ValueError):
            build_cli_args("rm -rf /")

    def test_builds_generate_args(self):
        args = build_cli_args(
            "generate", {"mode": "private", "area": "taian", "filter": True}
        )
        self.assertEqual(
            args, ["generate", "--mode", "private", "--area", "taian", "--filter", "true"]
        )

    def test_validates_required_params(self):
        with self.assertRaises(ValueError):
            build_cli_args("generate", {"mode": "private"})


class WebApiTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        (self.root / "data").mkdir()
        (self.root / "playlist").mkdir()

        self.db = IPTVDatabase(self.root / "data" / "iptv.db")
        self.db.set_setting(
            "config:area_codes",
            json.dumps({"taian": 240, "jinan": 242}),
        )
        self.db.save_raw_channels(
            [
                {"ChannelID": "ch1", "ChannelName": "CCTV1"},
                {"ChannelID": "ch2", "ChannelName": "CCTV2"},
            ]
        )
        (self.root / "playlist" / "test.m3u").write_text(
            "#EXTM3U\n", encoding="utf-8"
        )
        # Stub main.py for isolated subprocess execution tests
        (self.root / "main.py").write_text(
            "import sys\n"
            "print('@@PROGRESS@@ 1/2 正在处理')\n"
            "print('stub-args:', ' '.join(sys.argv[1:]))\n"
            "print('@@PROGRESS@@ 2/2 正在处理')\n"
            "print('[OK] completed')\n",
            encoding="utf-8",
        )

        manager = TaskManager(project_dir=self.root, db=self.db)
        self.app = create_app(project_dir=self.root, task_manager=manager)
        self.client = self.enterContext(TestClient(self.app))

    def test_index_and_status_endpoints(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("IPTVtool", res.text)

        status = self.client.get("/api/status")
        self.assertEqual(status.status_code, 200)
        body = status.json()
        self.assertEqual(body["raw"]["count"], 2)
        self.assertFalse(body["iptv"]["exists"])
        self.assertEqual(body["playlists"]["count"], 1)
        self.assertIn("taian", body["areas"])
        self.assertIn("jinan", body["areas"])
        self.assertIsNone(body["active_task"])

    def test_run_task_and_stream_logs(self):
        run_res = self.client.post(
            "/api/tasks/run",
            json={"command": "check", "params": {}},
        )
        self.assertEqual(run_res.status_code, 200)
        task_id = run_res.json()["id"]

        # Wait briefly for stub subprocess to finish
        detail = None
        for _ in range(30):
            r = self.client.get(f"/api/tasks/{task_id}")
            detail = r.json()
            if detail["status"] != "running":
                break
            time.sleep(0.05)

        self.assertIsNotNone(detail)
        self.assertEqual(detail["status"], "success")
        self.assertEqual(detail["exit_code"], 0)
        self.assertIn("stub-args: check", detail["logs"])
        self.assertIn("[OK] completed", detail["logs"])
        self.assertEqual(detail["progress"]["percent"], 100)
        self.assertEqual(detail["progress"]["current"], 2)

        # Verify SSE replay works for finished task
        with self.client.stream("GET", f"/api/tasks/{task_id}/stream") as stream:
            self.assertEqual(stream.status_code, 200)
            payload = "".join(stream.iter_text())
        self.assertIn("event: log", payload)
        self.assertIn("event: progress", payload)
        self.assertIn("stub-args: check", payload)
        self.assertIn("event: done", payload)

    def test_invalid_command_returns_400(self):
        res = self.client.post(
            "/api/tasks/run",
            json={"command": "invalid_cmd", "params": {}},
        )
        self.assertEqual(res.status_code, 400)

    def test_configs_read_and_update(self):
        res = self.client.get("/api/configs")
        self.assertEqual(res.status_code, 200)
        configs = res.json()["configs"]
        self.assertIn("formatter", configs)
        self.assertNotIn("area_codes", configs)

        upd = self.client.put(
            "/api/configs/formatter",
            json={"data": {"workers": 8, "timeshift": "test"}},
        )
        self.assertEqual(upd.status_code, 200)
        reloaded = json.loads(self.db.get_setting("config:formatter"))
        self.assertEqual(reloaded, {"workers": 8, "timeshift": "test"})

    def test_sort_rules_read_and_update(self):
        res = self.client.get("/api/sort-rules")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["unsorted_channels"], ["CCTV1", "CCTV2"])

        upd = self.client.put(
            "/api/sort-rules",
            json={
                "rules": [
                    {"group_name": "央视", "channel_name": "CCTV2"},
                    {"group_name": "央视", "channel_name": "CCTV1"},
                ]
            },
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["count"], 2)
        self.assertEqual(self.db.get_sort_order(), ["CCTV2", "CCTV1"])

        after = self.client.get("/api/sort-rules").json()
        self.assertEqual(after["unsorted_channels"], [])

    def test_tvg_rules_read_preview_and_save(self):
        res = self.client.get("/api/tvg-rules")
        self.assertEqual(res.status_code, 200)
        self.assertIn("strip:", res.json()["rules_text"])

        preview = self.client.post(
            "/api/tvg-rules/preview",
            json={
                "rules_text": 'strip: 高清, " "\nexact: CCTV1 => 央视一套',
                "sample_name": "CCTV1 高清",
                "sample_id": "1",
            },
        )
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview.json()["sample_result"], "央视一套")

        saved = self.client.put(
            "/api/tvg-rules",
            json={"rules_text": "exact: CCTV1 => 央视一套\n"},
        )
        self.assertEqual(saved.status_code, 200)
        self.assertEqual(saved.json()["rule_count"], 1)
        self.assertEqual(self.db.get_setting("tvg_name_rules"), "exact: CCTV1 => 央视一套\n")

        bad = self.client.put("/api/tvg-rules", json={"rules_text": "bad_cmd: x"})
        self.assertEqual(bad.status_code, 400)

    def test_group_rules_read_preview_and_save(self):
        res = self.client.get("/api/group-rules")
        self.assertEqual(res.status_code, 200)
        self.assertIn("default:", res.json()["rules_text"])

        preview = self.client.post(
            "/api/group-rules/preview",
            json={
                "rules_text": "contains: CCTV => 央视频道\ndefault: 其他频道\n",
                "sample_name": "CCTV1综合",
                "sample_id": "1",
            },
        )
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview.json()["sample_result"], "央视频道")

        saved = self.client.put(
            "/api/group-rules",
            json={"rules_text": "contains: CCTV => 央视频道\ndefault: 其他\n"},
        )
        self.assertEqual(saved.status_code, 200)
        self.assertEqual(saved.json()["rule_count"], 2)
        self.assertEqual(
            self.db.get_setting("group_rules"),
            "contains: CCTV => 央视频道\ndefault: 其他\n",
        )

    def test_m3u_profile_crud_generate_and_subscribe(self):
        self.db.save_formatted_channels(
            [
                {
                    "ChannelID": "ch1",
                    "ChannelName": "CCTV1综合",
                    "tvg_id": "1",
                    "tvg_name": "CCTV1",
                    "group_title": "央视频道",
                    "mul_live": "rtp://239.253.240.1:8000",
                    "uni_live": "rtsp://112.245.125.70:1554/live/ch1.sdp",
                    "uni_playback": "rtsp://112.245.125.70:1554/vod/ch1.rsc?tvdr=${(b)yyyyMMddHHmmss:utc}GMT-${(e)yyyyMMddHHmmss:utc}GMT",
                },
                {
                    "ChannelID": "ch2",
                    "ChannelName": "CCTV2财经",
                    "tvg_id": "2",
                    "tvg_name": "CCTV2",
                    "group_title": "央视频道",
                    "mul_live": "rtp://239.253.240.2:8000",
                    "uni_live": "rtsp://112.245.125.70:1554/live/ch2.sdp",
                    "uni_playback": "",
                },
            ]
        )

        create = self.client.post(
            "/api/profiles",
            json={
                "name": "ku9-home",
                "description": "酷9单播",
                "stream_type": "unicast",
                "area": "taian",
                "output_filename": "ku9-home.m3u",
                "live_rtsp_prefix": "http://proxy.local/rtsp/",
                "catchup_rtsp_prefix": "http://proxy.local/rtsp/",
                "player_format": "ku9",
                "enable_catchup": True,
                "exclude_ids": ["2"],
            },
        )
        self.assertEqual(create.status_code, 200)

        gen = self.client.post("/api/profiles/ku9-home/generate")
        self.assertEqual(gen.status_code, 200)
        self.assertEqual(gen.json()["channel_count"], 1)

        m3u = self.client.get("/m3u/ku9-home.m3u")
        self.assertEqual(m3u.status_code, 200)
        self.assertIn("http://proxy.local/rtsp/112.245.125.70:1554/live/ch1.sdp", m3u.text)
        self.assertIn("|UTC", m3u.text)
        self.assertNotIn("CCTV2", m3u.text)

        renamed = self.client.post(
            "/api/profiles",
            json={
                "original_name": "ku9-home",
                "name": "ku9-renamed",
                "stream_type": "unicast",
                "area": "taian",
                "player_format": "ku9",
                "exclude_ids": ["2"],
            },
        )
        self.assertEqual(renamed.status_code, 200)
        self.assertIsNone(self.db.get_m3u_profile("ku9-home"))
        self.assertIsNotNone(self.db.get_m3u_profile("ku9-renamed"))

        deleted = self.client.delete("/api/profiles/ku9-renamed")
        self.assertEqual(deleted.status_code, 200)

        # Multicast profile with area="all" generates all cities in one shot
        all_mul = self.client.post(
            "/api/profiles",
            json={
                "name": "all-cities-mul",
                "stream_type": "multicast",
                "area": "all",
                "output_filename": "multicast-{area}.m3u",
                "udpxy_base_url": "http://192.168.0.1:5140/{}",
                "exclude_ids": ["2"],
            },
        )
        self.assertEqual(all_mul.status_code, 200)
        gen_all = self.client.post("/api/profiles/all-cities-mul/generate")
        self.assertEqual(gen_all.status_code, 200)
        self.assertEqual(gen_all.json()["file_count"], 17)
        jinan_m3u = self.client.get("/m3u/multicast-jinan.m3u")
        self.assertEqual(jinan_m3u.status_code, 200)
        self.assertIn("239.253.242.1:8000", jinan_m3u.text)

        # Unicast profile with player_format="all" generates aptv, ku9, rtp2httpd
        all_fmt = self.client.post(
            "/api/profiles",
            json={
                "name": "all-fmt-uni",
                "stream_type": "unicast",
                "output_filename": "unicast-{format}.m3u",
                "player_format": "all",
                "enable_catchup": True,
                "exclude_ids": ["2"],
            },
        )
        self.assertEqual(all_fmt.status_code, 200)
        gen_fmt = self.client.post("/api/profiles/all-fmt-uni/generate")
        self.assertEqual(gen_fmt.status_code, 200)
        self.assertEqual(gen_fmt.json()["file_count"], 3)
        self.assertEqual(self.client.get("/m3u/unicast-aptv.m3u").status_code, 200)
        self.assertIn("|UTC", self.client.get("/m3u/unicast-ku9.m3u").text)
        self.assertIn("x-tvg-url=", self.client.get("/m3u/unicast-rtp2httpd.m3u").text)

    def test_channel_changes_crud(self):
        created = self.client.post(
            "/api/changes",
            json={"change_date": "2026-12-02", "summary": "上线频道: 测试台"},
        )
        self.assertEqual(created.status_code, 200)
        change_id = created.json()["changes"][0]["id"]

        upd = self.client.put(
            f"/api/changes/{change_id}",
            json={"change_date": "2026-12-03", "summary": "上线频道: 新测试台"},
        )
        self.assertEqual(upd.status_code, 200)

        listed = self.client.get("/api/changes").json()
        self.assertEqual(listed["changes"][0]["summary"], "上线频道: 新测试台")
        self.assertIn("新测试台", listed["markdown"])

        deleted = self.client.delete(f"/api/changes/{change_id}")
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.get("/api/changes").json()["changes"], [])


if __name__ == "__main__":
    unittest.main()
