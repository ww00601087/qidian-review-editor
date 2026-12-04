import unittest
from pathlib import Path

from editorx.chapters import analyze_chapters, split_chapters, hook_type

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = (ROOT / "examples" / "sample-3chapters.md").read_text(encoding="utf-8")


class TestSplit(unittest.TestCase):
    def test_three_chapters(self):
        chs = split_chapters(SAMPLE)
        self.assertEqual(len(chs), 3)
        self.assertIn("醒来", chs[0]["title"])
        self.assertTrue(chs[0]["text"].startswith("林默"))

    def test_single(self):
        chs = split_chapters("只有一段正文，没有章节标题。")
        self.assertEqual(len(chs), 1)

    def test_hook_type(self):
        self.assertEqual(hook_type("他知道，这一切才刚刚开始。"), "总结")
        self.assertEqual(hook_type("门外传来敲门声，一下，两下。"), "危机")


class TestAnalyzeChapters(unittest.TestCase):
    def setUp(self):
        self.r = analyze_chapters(SAMPLE, title="测试")

    def test_rows(self):
        self.assertEqual(len(self.r["chapters"]), 3)
        for row in self.r["chapters"]:
            self.assertGreater(row["chars"], 0)
            self.assertTrue(0 <= row["score"] <= 100)

    def test_repeated_hook(self):
        ids = [f["id"] for f in self.r["findings"]]
        self.assertIn("G1", ids)

    def test_no_lose(self):
        ids = [f["id"] for f in self.r["findings"]]
        self.assertIn("G2", ids)

    def test_score_range(self):
        self.assertTrue(0 <= self.r["score"] <= 100)
        self.assertIn(self.r["level"], {"推翻重写", "扑街相", "可改", "可投", "编辑会找你", "爆款相"})


if __name__ == "__main__":
    unittest.main()
