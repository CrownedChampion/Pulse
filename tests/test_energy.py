import runpy
import unittest
from pathlib import Path

measure = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/measure-energy"))["measure"]


def sample(wh, source="battery"):
    return {"source": source, "batteries": {"BAT0": {"energy_now": wh, "status": "Discharging"}},
            "idle_governor": "menu", "energy_preferences": ["balance_power"], "efficient_workqueues": "Y"}


def trial(*samples):
    now = [0.0]
    def tick(n):
        now[0] += n
    return measure(10 * (len(samples)-1), iter(samples).__next__, lambda: now[0], tick)


class Energy(unittest.TestCase):
    def test_energy_over_time(self):
        result = trial(sample(40), sample(39.98), sample(39.95))
        self.assertEqual(result["average_system_W"], 9)
        self.assertEqual(result["energy_used_Wh"], 0.05)

    def test_unusable_intervals(self):
        for end in [sample(41), sample(40), sample(None), sample(39, "ac"), sample(39, "unknown")]:
            with self.assertRaises(ValueError):
                trial(sample(40), end)
        with self.assertRaises(ValueError):
            trial(sample(40), sample(39, "ac"), sample(38))

    def test_changed_pack(self):
        end = sample(39)
        end["batteries"]["BAT1"] = end["batteries"].pop("BAT0")
        with self.assertRaises(ValueError):
            trial(sample(40), end)
