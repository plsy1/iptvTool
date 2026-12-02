import unittest

from modules.tvg_rules import TvgNameRuleEngine, default_rules_from_config


class TvgNameRuleEngineTest(unittest.TestCase):
    def test_default_rules_handle_cctv_and_mappings(self):
        rules_text = default_rules_from_config(
            {
                "tvg_name_map_by_tvg_id": {"8": "CCTV5+"},
                "tvg_name_map_by_tvg_name": {
                    "CCTV少儿": "CCTV14",
                    "CCTV4中文国际欧洲": "CCTV4欧洲",
                    "齐鲁": "山东齐鲁",
                },
            }
        )
        engine = TvgNameRuleEngine(rules_text)

        self.assertEqual(engine.apply("CCTV1综合", "1"), "CCTV1")
        self.assertEqual(engine.apply("CCTV5+高清", "8"), "CCTV5+")
        self.assertEqual(engine.apply("CCTV4K超高清", "20"), "CCTV4K")
        self.assertEqual(engine.apply("CCTV4中文国际欧洲", "6"), "CCTV4欧洲")
        self.assertEqual(engine.apply("CCTV少儿高清", "14"), "CCTV14")
        self.assertEqual(engine.apply("CCTV10科教", "10"), "CCTV10")
        self.assertEqual(engine.apply("CCTV18测试", "18"), "CCTV18测试")
        self.assertEqual(engine.apply("齐鲁高清", "30"), "山东齐鲁")
        self.assertEqual(engine.apply("北京卫视4K超高清", "190"), "北京卫视4K")

    def test_id_rule_short_circuits_subsequent_rules(self):
        engine = TvgNameRuleEngine(
            'strip: 超高清, 高清, " "\n'
            "id: 97 => CCTV16超高清\n"
            r"regex: ^(CCTV(?:1[0-7]|[1-9]))(?!\d|\+|$|K$|欧洲$|美洲$).+$ => \1"
            "\n"
        )
        self.assertEqual(engine.apply("CCTV16 4K超高清", "97"), "CCTV16超高清")

    def test_custom_replace_and_regex_order(self):
        engine = TvgNameRuleEngine(
            """
            # 注释行
            strip: 高清, " "
            replace: 广播电视台 =>
            regex: ^(.+)频道$ => \\1
            exact: 山东经济 => 山东经视
            """
        )
        self.assertEqual(engine.apply("山东 广播电视台 经济 频道 高清"), "山东经视")

    def test_reports_line_number_on_invalid_rule(self):
        with self.assertRaisesRegex(ValueError, "第 2 行"):
            TvgNameRuleEngine("strip: 高清\nunknown: a => b\n")

        with self.assertRaisesRegex(ValueError, "第 1 行"):
            TvgNameRuleEngine("regex: [unclosed => x")


if __name__ == "__main__":
    unittest.main()
