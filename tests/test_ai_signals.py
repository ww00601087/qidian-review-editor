import unittest

from editorx.heuristics import analyze

# 约 600 字、20 处破折号
DASH = "他站在门口——没有进去——也没有回头。风把门吹开了一条缝——里面很黑——他听见有人咳嗽。\n" * 12

# 提示语与空转句
PROMPT = (
    "他坐下来，先说结论。核心是：先活下去。\n"
    "这件事的关键是：钱在哪里。\n"
    "说白了：没人会帮他。\n"
    "接下来的安排主要有以下几种情况：\n"
    + "他需要把今天的活干完，然后去一趟城南。" * 30
)

# 15 句等长（各约 8 字），段数少
FLAT = "他今天去上班了。\n" * 15 + "路上人不多，天有点冷。\n" * 5


class TestAISignals(unittest.TestCase):
    def ids(self, text):
        r = analyze(text)
        return {f["id"] for f in r["findings"]}, r

    def test_dash_density(self):
        ids, r = self.ids(DASH)
        self.assertIn("R16", ids)
        self.assertGreater(r["stats"]["dash_per_k"], 10)

    def test_prompt_colon(self):
        ids, r = self.ids(PROMPT)
        self.assertIn("R18", ids)
        self.assertGreaterEqual(r["stats"]["prompt_colon_hits"], 3)

    def test_flat_sentences(self):
        ids, r = self.ids(FLAT)
        self.assertIn("R19", ids)
        self.assertLess(r["stats"]["sentence_cv"], 0.35)

    def test_single_dash_not_flagged(self):
        text = "他推开门。屋里没人。桌上有一封信——没有署名。" + "他站着没动。" * 120
        ids, _ = self.ids(text)
        self.assertNotIn("R16", ids)
        self.assertNotIn("R17", ids)

    def test_summary_ending_uses_new_words(self):
        r = analyze("他走了。综上所述，这一切都值得。")
        self.assertIn("总结式收尾", r["stats"]["hook_note"])


if __name__ == "__main__":
    unittest.main()
