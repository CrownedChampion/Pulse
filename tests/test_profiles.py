"""Run with python3 -m unittest discover -s tests."""
import os
import runpy
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
TOOLS = runpy.run_path(str(ROOT / "platform/pulsectl"))
run = TOOLS["run_workload"]
R3 = "6.12.122-pulse-r3-amd64"


class Profiles(unittest.TestCase):
    def test_kernel_identity(self):
        for release, name in ((R3, "Pulse R3"), ("6.12.118-pulse-r2-amd64", "Pulse R2"),
                              ("6.12.122+deb13-amd64", "Linux")):
            with patch("os.uname", return_value=types.SimpleNamespace(release=release)):
                self.assertEqual(TOOLS["kernel_identity"]()["name"], name)

    def test_power_sources(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            power = root / "class/power_supply"
            battery = power / "BAT0"
            battery.mkdir(parents=True)
            (battery / "type").write_text("Battery")
            (battery / "status").write_text("Discharging")
            (battery / "energy_now").write_text("25000000")
            (battery / "power_now").write_text("6250000")
            (battery / "energy_full").write_text("unknown")
            ac = power / "AC"
            ac.mkdir()
            (ac / "type").write_text("USB_PD")
            (ac / "online").write_text("1")
            data = TOOLS["energy"](root)
            self.assertEqual(data["source"], "battery")
            self.assertEqual(data["batteries"]["BAT0"]["power_now"], 6.25)
            self.assertEqual(data["batteries"]["BAT0"]["energy_now"], 25.0)
            self.assertIsNone(data["batteries"]["BAT0"]["energy_full"])
            (battery / "scope").write_text("Device")
            self.assertEqual(TOOLS["energy"](root)["source"], "ac")
            self.assertFalse(TOOLS["energy"](root)["batteries"])
            (ac / "online").write_text("0")
            self.assertEqual(TOOLS["energy"](root)["source"], "unknown")

    def test_hint_policy(self):
        choose = TOOLS["scheduler_hint"]
        for power in ("battery", "unknown"):
            self.assertIsNone(choose("gaming", None, True, power))
        self.assertEqual(choose("gaming", None, True, "ac"), "boost")
        self.assertEqual(choose("battery", None, True, "ac"), "efficient")
        self.assertEqual(choose("interactive", "power-saver", False, "ac"), "efficient")
        self.assertIsNone(choose("balanced", None, False, "ac"))

    def test_no_second_launch(self):
        with tempfile.TemporaryDirectory() as d:
            marker = Path(d) / "starts"
            cmd = [sys.executable, "-c",
                   "import sys;open(sys.argv[1],'a').write('x');sys.exit(19)", str(marker)]
            with patch.dict(run.__globals__, have_user_manager=lambda: False), patch("os.geteuid", return_value=1000):
                self.assertEqual(run("balanced", None, cmd), 19)
                self.assertEqual(marker.read_text(), "x")

    def test_helper_precedes_app_and_preserves_arguments(self):
        for manager in (True, False):
            with patch.dict(run.__globals__, have_user_manager=lambda: manager, power_source=lambda: "ac",
                            kernel_identity=lambda: {"release": R3}, power_profile_available=lambda _: False), \
                    patch("os.geteuid", return_value=1000), patch.object(Path, "is_file", return_value=True), \
                    patch("subprocess.run") as invoke:
                invoke.return_value.returncode = 27
                cmd = ["/tmp/test app", "--argument", "one two"]
                self.assertEqual(run("gaming", None, cmd, performance=True), 27)
                invoke.assert_called_once()
                argv = invoke.call_args.args[0]
                self.assertEqual(argv[-5:], ["boost", "--", *cmd])
                self.assertTrue(argv[-6].endswith("/pulse-exec"))
                self.assertEqual(argv[0] == "/usr/bin/systemd-run", manager)

    def test_no_root_or_blank_workloads(self):
        with self.assertRaises(ValueError):
            run("balanced", None, [])
        with patch("os.geteuid", return_value=0), self.assertRaises(ValueError):
            run("gaming", None, ["/bin/true"])


if __name__ == "__main__":
    unittest.main()
