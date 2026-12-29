"""Offline checks for the 3-gang package: pins, LED positions and equal channels."""
from pathlib import Path
import re
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]


class Loader(yaml.SafeLoader):
    pass


for tag in ("!secret", "!lambda", "!include", "!extend"):
    Loader.add_constructor(tag, lambda loader, node: loader.construct_scalar(node))


def load(name):
    return yaml.load((ROOT / name).read_text(), Loader=Loader)


def only(text, channel):
    """All names of one channel, with the channel letter taken out."""
    names = re.findall(rf"\b(?:master_)?(?:indicator|channel|relay|default_channel|button)_{channel}(?:_\w+)?\b", text)
    return sorted(re.sub(rf"_{channel}(?=_|$)", "_#", n) for n in names)


class ThreeGangTests(unittest.TestCase):
    def setUp(self):
        self.config = load("switchman_m5_3_gang.yaml")
        self.text = (ROOT / "switchman_m5_3_gang.yaml").read_text()

    def test_pins_match_the_board(self):
        subs = self.config["substitutions"]
        self.assertEqual([subs[f"button_{c}_gpio"] for c in "abc"], ["GPIO04", "GPIO00", "GPIO15"])
        self.assertEqual([subs[f"relay_{c}_gpio"] for c in "abc"], ["GPIO23", "GPIO19", "GPIO22"])

    def test_every_channel_has_the_same_parts(self):
        self.assertEqual(only(self.text, "a"), only(self.text, "b"))
        self.assertEqual(only(self.text, "b"), only(self.text, "c"))

    def test_each_channel_uses_its_own_button_relay_and_led(self):
        for c in "abc":
            with self.subTest(channel=c):
                button = next(b for b in self.config["binary_sensor"] if b["id"] == f"channel_{c}_button")
                self.assertEqual(button["pin"]["number"], f"${{button_{c}_gpio}}")
                relay = next(r for r in self.config["switch"] if r["id"] == f"relay_{c}")
                self.assertEqual(relay["pin"], f"${{relay_{c}_gpio}}")
                lights = [x for x in self.config["light"] if x["id"].startswith(f"indicator_{c}_")]
                self.assertEqual(len(lights), 4)
                for light in lights:
                    segment = light["segments"][0]
                    self.assertEqual({segment["from"], segment["to"]}, {f"${{indicator_{c}_index}}"})

    def test_tracked_state_uses_the_led_position_of_its_channel(self):
        tracked = load("switchman_m5_tracked_state.yaml")
        index = tracked["defaults"]["tracked_led_index"]
        for c, old in zip("abc", "012"):  # the fallback keeps 1-gang and 2-gang devices as they were
            self.assertIn(f'indicator_{c}_index | default("{old}")', index)
        segment = tracked["light"][0]["segments"][0]
        self.assertEqual({segment["from"], segment["to"]}, {"${ tracked_led_index }"})

    def test_lint_stops_at_the_first_broken_package(self):
        makefile = (ROOT / "Makefile").read_text()
        self.assertIn("switchman_m5_3_gang.yaml", makefile)
        self.assertIn("esphome config $$file || exit 1;", makefile)

    def test_all_packages_have_the_same_version(self):
        versions = {load(f"switchman_m5_{n}_gang.yaml")["substitutions"]["package_version"] for n in (1, 2, 3)}
        self.assertEqual(len(versions), 1)

    def test_kitchen_device_file_sets_all_three_channels(self):
        mini = load("minis/kitchen-light-switch.yaml")
        self.assertEqual(mini["packages"]["remote_package"]["files"], ["switchman_m5_3_gang.yaml"])
        known = self.config["substitutions"]
        for name in (n for n in mini["substitutions"] if "channel_" in n):
            self.assertIn(name, known)
        for c in "abc":
            self.assertIn(f"default_channel_{c}_mode", mini["substitutions"])

    def test_shared_scripts_cover_all_channels(self):
        boot = str(self.config["esphome"]["on_boot"])
        tick = next(s for s in self.config["script"] if s["id"] == "indicator_tick")["then"][0]["lambda"]
        for c in "abc":
            self.assertIn(f"relay_{c}_apply_target_mode", boot)
            self.assertIn(f"id(indicator_{c}_led),", tick)
        self.assertEqual(tick.count("render_pixel(\n"), 3)
        self.assertIn("a_holding || b_holding || c_holding", tick)


if __name__ == "__main__":
    unittest.main()
