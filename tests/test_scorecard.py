import unittest

from editorx.scorecard import ALL_ITEMS, score_text, tier


class TestScorecard(unittest.TestCase):
    def test_checklist_size(self):
        self.assertEqual(len(ALL_ITEMS), 100)

    def test_duplicate_name_merged(self):
        r = score_text("他走进屋子，桌上放着一封信。他拆开，看了很久。\n" * 20)
        self.assertEqual(r["coverage"], 99)
        names = [it["name"] for it in r["items"] if it["group"] == "内容质量"]
        self.assertIn("人物一致性", names)

    def test_tiers(self):
        self.assertEqual(tier(59), "重写吧")
        self.assertIn("勉强", tier(60))
        self.assertIn("差不多", tier(70))
        self.assertIn("前 500 字", tier(80))
        self.assertIn("内投", tier(90))
        self.assertIn("QQ", tier(100))

    def test_unjudged_counted_conservatively(self):
        r = score_text("短。")
        self.assertGreater(r["judged"], 0)
        self.assertLessEqual(r["total"], r["avg"])

    def test_low_quality_draft_below_good(self):
        bad = score_text("他推开门。屋里没人。桌上有一封信——没有署名。\n" * 20)
        good = score_text("“你来了。”\n“坐。”\n" * 20 + "他把碗放下，刀口还在滴血。\n" * 10)
        self.assertLess(bad["total"], good["total"])


if __name__ == "__main__":
    unittest.main()
