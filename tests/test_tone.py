import unittest

from editorx.heuristics import analyze

FLAT_DIALOGUE = (
    "“你来了。”\n“坐。”\n“喝茶吗？”\n“不喝。”\n" * 8
    + "他看着她，没有说话。\n" * 20
)

TONE_DIALOGUE = (
    "“你来了啊。”\n“坐吧。”\n“喝茶嘛？”\n“不喝呢。”\n" * 8
    + "他看着她，没有说话。\n" * 20
)

PRECISION = "他退了半寸，眼神沉了三分。手往回缩半寸，语气缓了半分。\n" * 20

DE_STACK = "这是一段修饰很多的句子，美丽的温柔的安静的句子。\n" * 30


class TestToneAndPrecision(unittest.TestCase):
    def ids(self, text):
        r = analyze(text)
        return {f["id"] for f in r["findings"]}, r

    def test_flat_dialogue_flagged(self):
        ids, r = self.ids(FLAT_DIALOGUE)
        self.assertIn("R21", ids)
        self.assertLess(r["stats"]["tone_per_100"], 1.2)

    def test_tone_dialogue_not_flagged(self):
        ids, _ = self.ids(TONE_DIALOGUE)
        self.assertNotIn("R21", ids)

    def test_fake_precision_flagged(self):
        ids, r = self.ids(PRECISION)
        self.assertIn("R22", ids)
        self.assertGreater(r["stats"]["fake_precision_per_k"], 8)

    def test_de_stack_flagged(self):
        ids, r = self.ids(DE_STACK)
        self.assertIn("R24", ids)
        self.assertGreaterEqual(r["stats"]["de_per_100"], 9)

    def test_no_dialogue_no_tone_issue(self):
        ids, _ = self.ids("他走进屋子，桌上放着一封信。他拆开，看了很久。\n" * 30)
        self.assertNotIn("R21", ids)


if __name__ == "__main__":
    unittest.main()
