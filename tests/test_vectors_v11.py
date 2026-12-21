"""The shared vectors file must match what rules/ebid_rules.py gives today (so the JS port can trust it)."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_vectors_v11 as M  # noqa: E402


class Vectors(unittest.TestCase):
    def test_vectors_file_is_current(self):
        with open(M.OUT, encoding="utf-8") as f:
            saved = json.load(f)
        self.assertEqual(saved, json.loads(json.dumps(M.build(), ensure_ascii=False)))

    def test_vectors_cover_every_status_kind(self):
        with open(M.OUT, encoding="utf-8") as f:
            saved = json.load(f)
        seen = {s for v in saved["vectors"] for s in v["status"].values()}
        self.assertTrue({"pass", "fail", "need_data", "warn", "not_applicable", "not_in_effect"} <= seen, seen)
        self.assertEqual({v["level"] for v in saved["vectors"]} >= {"stop", "warn"}, True)
