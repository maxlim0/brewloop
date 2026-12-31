import unittest

from coffee import bluetooth


class FakePower:
    def __init__(self, on=False, can_set=True, on_after=None):
        self.on, self.can_set, self.on_after, self.reads = on, can_set, on_after, 0

    def get(self):
        self.reads += 1
        if self.on_after is not None and self.reads >= self.on_after:
            self.on = True
        return self.on

    def set(self, on):
        if self.can_set:
            self.on = on


def run(p):
    said = []
    ok = bluetooth.ensure_on(p, say=said.append, sleep=lambda s: None, out=lambda s: None)
    return ok, said


class EnsureOn(unittest.TestCase):
    def test_already_on_silent(self):
        self.assertEqual(run(FakePower(on=True)), (True, []))

    def test_switched_on_by_itself(self):
        self.assertEqual(run(FakePower()), (True, [bluetooth.DONE]))

    def test_asks_until_the_owner_switches_it_on(self):
        ok, said = run(FakePower(can_set=False, on_after=50))  # on during the second wait
        self.assertTrue(ok)
        self.assertEqual(said, [bluetooth.ASK, bluetooth.ASK])

    def test_three_asks_then_gives_up(self):
        ok, said = run(FakePower(can_set=False))
        self.assertFalse(ok)
        self.assertEqual(said, [bluetooth.ASK] * 3)


if __name__ == "__main__":
    unittest.main()
