import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path

from editorx.reviewfile import audit_draft

ROOT = Path(__file__).resolve().parent.parent
SINGLE = ROOT / "examples" / "sample-draft.md"
MULTI = ROOT / "examples" / "sample-3chapters.md"


class TestAudit(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.draft = self.tmp / "第001章.md"
        shutil.copy(SINGLE, self.draft)
        self.hash = hashlib.md5(self.draft.read_bytes()).hexdigest()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_single_writes_review_only(self):
        paths = audit_draft(self.draft, title="测试书", genre="都市")
        self.assertEqual(len(paths), 1)
        out = paths[0]
        self.assertTrue(out.exists())
        text = out.read_text(encoding="utf-8")
        self.assertIn("findings:", text)
        self.assertIn("改稿回执", text)
        self.assertIn("问题清单", text)
        self.assertIn("就当我抽风了", text)
        # 正文一个字节都没动
        self.assertEqual(self.hash, hashlib.md5(self.draft.read_bytes()).hexdigest())

    def test_second_round_compare_and_history(self):
        audit_draft(self.draft, title="测试书")
        out = self.tmp / "_审稿" / "第001章_审稿.md"
        text = out.read_text(encoding="utf-8")
        text = text.replace("| R05 | 未填 |", "| R05 | 已改 |")
        out.write_text(text, encoding="utf-8")

        audit_draft(self.draft, title="测试书")
        new = out.read_text(encoding="utf-8")
        self.assertIn("与上一版对比", new)
        self.assertIn("回执说已改、复检仍在", new)
        history = list((self.tmp / "_审稿" / "_history").glob("*.md"))
        self.assertTrue(history)

    def test_multi_chapters(self):
        draft = self.tmp / "前三章.md"
        shutil.copy(MULTI, draft)
        paths = audit_draft(draft, title="测试书")
        self.assertEqual(len(paths), 4)
        names = sorted(p.name for p in paths)
        self.assertIn("00_汇总.md", names)
        self.assertEqual(sum(1 for n in names if n.startswith("第0")), 3)
        self.assertIn("全局问题", (self.tmp / "_审稿" / "00_汇总.md").read_text(encoding="utf-8"))

    def test_out_dir_override(self):
        target = self.tmp / "自定义审稿"
        paths = audit_draft(self.draft, project_dir=self.tmp, out_dir=target)
        self.assertTrue(paths[0].is_file())
        self.assertEqual(paths[0].parent, target)


if __name__ == "__main__":
    unittest.main()
