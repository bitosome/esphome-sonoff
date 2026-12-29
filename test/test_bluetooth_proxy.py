"""Offline checks for the optional Bluetooth proxy package and its address filter."""
from pathlib import Path
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]


class Loader(yaml.SafeLoader):
    pass


for tag in ("!secret", "!lambda", "!include"):
    Loader.add_constructor(tag, lambda loader, node: loader.construct_scalar(node))


def load(name):
    return yaml.load((ROOT / name).read_text(), Loader=Loader)


class BluetoothProxyTests(unittest.TestCase):
    def test_base_packages_default_to_no_exclusions(self):
        for file in ("switchman_m5_1_gang.yaml", "switchman_m5_2_gang.yaml", "switchman_m5_3_gang.yaml"):
            with self.subTest(file=file):
                subs = load(file)["substitutions"]
                self.assertEqual(subs["bluetooth_proxy_enabled"], "false")
                self.assertEqual(subs["bluetooth_proxy_exclude"], [])
                self.assertEqual(subs["bluetooth_proxy_components_source"], "github://bitosome/esphome-sonoff@main")

    def test_proxy_package_wires_the_filter(self):
        config = load("switchman_m5_bluetooth_proxy.yaml")
        self.assertEqual(config["external_components"][0]["components"], ["bluetooth_proxy_filter"])
        self.assertEqual(config["bluetooth_proxy_filter"]["exclude"], "${bluetooth_proxy_exclude}")

    def test_lock_switches_exclude_each_others_lock(self):
        expected = {
            "minis/utility-room-light-switch.yaml": ["B0:44:9C:17:73:8D"],
            "minis/workshop-light-switch.yaml": ["B0:44:9C:17:73:73"],
        }
        for file, macs in expected.items():
            with self.subTest(file=file):
                subs = load(file)["substitutions"]
                self.assertEqual(subs["bluetooth_proxy_enabled"], "true")
                self.assertEqual(subs["bluetooth_proxy_exclude"], macs)

    def test_component_files_exist(self):
        for name in ("__init__.py", "bluetooth_proxy_filter.h"):
            self.assertTrue((ROOT / "components" / "bluetooth_proxy_filter" / name).is_file())


if __name__ == "__main__":
    unittest.main()
