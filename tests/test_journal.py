"""Journal checks: uv run python -m unittest discover tests"""
import unittest
from pathlib import Path

from coffee import journal as J
from coffee.report import build

ROOT = Path(__file__).resolve().parent.parent
LOT = {"type": "lot", "id": "x", "name": "X"}
WATER = {"type": "water", "id": "w", "name": "W"}


class RealJournal(unittest.TestCase):
    def setUp(self):
        self.recs = J.load(ROOT / "data" / "journal.jsonl")

    def test_consistent(self):
        self.assertEqual(J.check(self.recs, ROOT), [])

    def test_state(self):
        s = J.state(self.recs)
        last = [b for b in s.brews if b.get("grinder") == "j-ultra"][-1]  # file order is date order
        self.assertEqual(s.grinders["j-ultra"]["grind"], last["grind"])
        self.assertEqual(s.recipe("simplo-ora", "v60")["params"]["grind"], 21)
        self.assertIn("simplo-ora", build(s))


class Checks(unittest.TestCase):
    def errs(self, *recs):
        return J.check([LOT, WATER, *recs])

    def test_good(self):
        b = {"type": "brew", "id": "b1", "date": "2026-12-01", "lot": "x", "method": "v60", "water": "w",
             "grinder": "comandante", "grind": 21, "taste": {"acidity": 2, "score": 5}}
        r = {"type": "recipe", "date": "2026-12-01", "lot": "x", "method": "v60", "after": "b1", "text": "same"}
        self.assertEqual(self.errs(b, r), [])

    def test_bad(self):
        out = self.errs(
            {"type": "brew", "id": "b1", "date": "01-12-26", "lot": "y", "method": "aeropress", "water": "z",
             "grinder": "other", "taste": {"acidity": 12, "salt": 1}},
            {"type": "brew", "id": "b1", "date": "2026-12-02", "lot": "x", "method": "v60"},
            {"type": "recipe", "date": "2026-12-02", "lot": "x", "method": "v60", "after": "b9", "text": "t"},
            {"type": "photo"})
        for want in ("date must be", "unknown lot", "unknown method", "unknown water", "unknown grinder",
                     "taste acidity", "unknown taste field", "duplicate brew id", "not an earlier brew", "unknown type"):
            self.assertTrue(any(want in e for e in out), want)

    def test_merge_and_latest(self):
        s = J.state([LOT, {"type": "lot", "id": "x", "in_stock": False},
                     {"type": "brew", "id": "a", "date": "2026-12-05", "lot": "x", "method": "v60", "grinder": "comandante", "grind": 20},
                     {"type": "brew", "id": "b", "date": "2026-12-01", "lot": "x", "method": "v60", "grinder": "comandante", "grind": 25},
                     {"type": "recipe", "date": "2026-12-01", "lot": "x", "method": "v60", "text": "old"},
                     {"type": "recipe", "date": "2026-12-05", "lot": "x", "method": "v60", "text": "new"}])
        self.assertEqual(s.lots["x"], {"id": "x", "name": "X", "in_stock": False})
        self.assertEqual(s.grinders["comandante"]["grind"], 20)  # by date, not line order
        self.assertEqual(s.recipe("x", "v60")["text"], "new")


if __name__ == "__main__":
    unittest.main()
