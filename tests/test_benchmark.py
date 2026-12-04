import unittest
from pathlib import Path

from editorx.benchmark import compare, load_samples, profile

ROOT = Path(__file__).resolve().parent.parent
DRAFT = (ROOT / "examples" / "sample-draft.md").read_text(encoding="utf-8")
SAMPLES = ROOT / "examples" / "benchmark-samples"


class TestBenchmark(unittest.TestCase):
    def setUp(self):
        self.cmp = compare(DRAFT, load_samples(SAMPLES))

    def test_load(self):
        files = load_samples(SAMPLES)
        self.assertGreaterEqual(len(files), 1)
        self.assertEqual(files[0]["name"], "及格开篇")

    def test_ratio_bounded(self):
        for row in self.cmp["samples"]:
            if row["conflict_ratio"] is not None:
                self.assertTrue(0 <= row["conflict_ratio"] <= 1)

    def test_detects_setting(self):
        ids = [f["id"] for f in self.cmp["findings"]]
        self.assertIn("B1", ids)

    def test_profile(self):
        p = profile(DRAFT)
        self.assertTrue(0 <= p["setting_density"] <= 1)


if __name__ == "__main__":
    unittest.main()
