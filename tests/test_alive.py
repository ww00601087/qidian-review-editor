import tempfile
import unittest
from pathlib import Path

from editorx.heuristics import analyze
from editorx.settings import discover, load

CALM = (
    "“走吧。”\n“嗯。”\n“你不怕？”\n“怕。”\n“那你还去？”\n“去。”\n" * 3
    + "他没说话，没抬头，不动声色地站着，平静得像块石头。\n" * 10
)

TONE_LABEL = "他语气平平地说：“走吧。”\n" * 8 + "屋里很静。\n" * 10


class TestAlive(unittest.TestCase):
    def ids(self, text, setting_text=""):
        r = analyze(text, setting_text=setting_text)
        return {f["id"] for f in r["findings"]}, r

    def test_tone_label_flagged(self):
        ids, _ = self.ids(TONE_LABEL)
        self.assertIn("R25", ids)

    def test_too_calm_flagged(self):
        ids, r = self.ids(CALM)
        self.assertIn("R26", ids)
        self.assertFalse(r["stats"]["calm_exempt"])

    def test_calm_exempt_by_setting(self):
        ids, r = self.ids(CALM, setting_text="主角性格：冷静，寡言，喜怒不形于色。")
        self.assertNotIn("R26", ids)
        self.assertTrue(r["stats"]["calm_exempt"])

    def test_settings_discover_and_load(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "_设定").mkdir()
            (p / "_设定" / "大纲.md").write_text("第一幕：抄账。第二幕：入狱。", encoding="utf-8")
            (p / "人设.md").write_text("齐录：书办，记性好。", encoding="utf-8")
            files = discover(p)
            text = load(files)
            self.assertEqual(len(files), 2)
            self.assertIn("第一幕", text)
            self.assertIn("记性好", text)


if __name__ == "__main__":
    unittest.main()
