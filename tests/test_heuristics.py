"""机器体检的回归测试。"""

import unittest
from pathlib import Path

from editorx.heuristics import analyze, count_hanzi, _hook_status

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "examples" / "sample-draft.md"


class TestSampleDraft(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = SAMPLE.read_text(encoding="utf-8")
        cls.result = analyze(cls.text, title="大道之始", genre="玄幻")

    def test_counts(self):
        self.assertGreater(count_hanzi(self.text), 800)
        self.assertGreater(self.result["stats"]["paragraphs"], 5)

    def test_catches_setting_dump(self):
        ids = [f["id"] for f in self.result["findings"]]
        self.assertIn("R05", ids)   # 设定压剧情
        self.assertGreaterEqual(self.result["stats"]["setting_density"], 0.35)

    def test_catches_ai_flavor(self):
        ids = [f["id"] for f in self.result["findings"]]
        self.assertIn("R10", ids)   # AI 味偏重

    def test_catches_bad_ending(self):
        ids = [f["id"] for f in self.result["findings"]]
        self.assertIn("R12", ids)   # 总结式结尾，不算钩子

    def test_score_in_range(self):
        self.assertGreaterEqual(self.result["score"], 8)
        self.assertLessEqual(self.result["score"], 84)
        self.assertLess(self.result["score"], 50)


class TestHook(unittest.TestCase):
    def test_anti_hook_wins(self):
        ok, hit = _hook_status("他站在门口，笑了。他知道，这一切，才刚刚开始。")
        self.assertFalse(ok)
        self.assertIn("才刚刚开始", hit)

    def test_real_hook(self):
        ok, hit = _hook_status("门被推开，一个浑身是血的人倒进来，手里攥着他的照片。")
        self.assertTrue(ok)


class TestCleanText(unittest.TestCase):
    def test_no_ai_or_hook_false_positive(self):
        text = (
            "陈默蹲在修车铺门口，手里攥着一张皱巴巴的欠条。\n\n"
            "“今天必须还。”老板把扳手往地上一扔。\n\n"
            "陈默没抬头。他数了数口袋里的零钱，三百二十七块，差两千。\n\n"
            "门外传来刹车声。一辆黑色面包车停在路边，车门开了，一个人影站起来，手里拎着一把刀。"
        )
        result = analyze(text)
        ids = [f["id"] for f in result["findings"]]
        self.assertNotIn("R12", ids)
        self.assertNotIn("R10", ids)


if __name__ == "__main__":
    unittest.main()
