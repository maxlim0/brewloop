"""Replay the after-shot scale autopilot (timer zero at the cup lift, tare when the cup is back)."""
import asyncio
import json
import unittest
from pathlib import Path

from coffee.devices.k2.follow import finish_timer

REC = Path(__file__).resolve().parent.parent / "recordings" / "LaCava Black Art" / "espresso"


class Fake:
    def __init__(self):
        self.on_weight, self.timer_ms, self.now, self.sent = [], 0, 0.0, []

    def t(self):
        return self.now

    def scale_command(self, name):
        self.sent.append((round(self.now, 1), name))
        return True

    def write(self, d):
        pass


async def replay(path: Path, pump_end: float) -> list:
    s = Fake()
    task = asyncio.create_task(finish_timer(s, lambda: s.now < pump_end))
    for line in path.read_text().splitlines():
        d = json.loads(line)
        if d.get("type") != "w" or d["t"] < pump_end - 1:
            continue
        s.now, s.timer_ms = d["t"], d["ms"]
        for f in list(s.on_weight):
            f(d["t"], d["g"])
        await asyncio.sleep(0.25 if d["t"] < pump_end + 0.5 else 0)
    task.cancel()
    return s.sent


class AfterShot(unittest.TestCase):
    def test_28_12_evening(self):
        f = REC / "2026-12-28_16-46-21_espresso-blackart.jsonl"
        if not f.exists():
            self.skipTest("recording not here")
        sent = asyncio.run(replay(f, 442.14))
        self.assertEqual([n for _, n in sent], ["timer_zero", "tare"])
        self.assertAlmostEqual(sent[0][0], 459.8, delta=0.5)  # cup lifted at 459.4
        self.assertTrue(492.5 <= sent[1][0] <= 495)  # cup back on the free scale at 492.5


if __name__ == "__main__":
    unittest.main()
