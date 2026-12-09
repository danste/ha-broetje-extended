"""Focused checks for added read-only IWR entities without Home Assistant installed."""

import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "broetje_heating"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class VerifiedIwrReadsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for name, path in (
            ("custom_components", ROOT / "custom_components"),
            ("custom_components.broetje_heating", COMPONENT),
            ("custom_components.broetje_heating.devices", COMPONENT / "devices"),
        ):
            package = types.ModuleType(name)
            package.__path__ = [str(path)]
            sys.modules[name] = package
        load_module("custom_components.broetje_heating.const", COMPONENT / "const.py")
        cls.extra = load_module(
            "custom_components.broetje_heating.devices.iwr_verified_reads",
            COMPONENT / "devices" / "iwr_verified_reads.py",
        )
        cls.iwr = load_module(
            "custom_components.broetje_heating.devices.iwr",
            COMPONENT / "devices" / "iwr.py",
        )

    def test_exact_addresses_scaling_and_no_write_entities(self):
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        expected = {
            "dhw_minimum_heating_time": (477, "uint8", 1),
            "dhw_maximum_production_time": (478, "uint8", 1),
            "backup_block_outdoor_temperature": (487, "int16", 0.01),
            "backup_stage_start_delay": (488, "uint16", 1),
            "hybrid_mode_appliance": (464, "uint8", 1),
            "hybrid_mode_backup": (9221, "uint8", 1),
            "hybrid_boiler_efficiency_appliance": (471, "uint8", 0.01),
            "hybrid_primary_energy_cop_threshold_backup": (9229, "uint16", 0.01),
        }
        for key, (address, dtype, scale) in expected.items():
            with self.subTest(key=key):
                register = config["register_map"][key]
                self.assertEqual((register["address"], register["data_type"], register["scale"]), (address, dtype, scale))
                self.assertFalse(register["writable"])
                self.assertIn(key, config["sensors"])
                self.assertNotIn(key, config["numbers"])
                self.assertNotIn(key, config["selects"])

    def test_all_new_entities_have_description_and_translation(self):
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        translations = [
            json.loads(path.read_text(encoding="utf-8"))["entity"]["sensor"]
            for path in (
                COMPONENT / "strings.json",
                COMPONENT / "translations" / "de.json",
                COMPONENT / "translations" / "en.json",
            )
        ]
        for key, sensor in self.extra.IWR_VERIFIED_READ_SENSORS.items():
            with self.subTest(key=key):
                self.assertTrue(sensor["description_de"])
                self.assertTrue(sensor["description_en"])
                self.assertIn(key, self.extra.IWR_VERIFIED_READ_REGISTERS)
                self.assertFalse(config["register_map"][key]["writable"])
                self.assertNotIn(key, config["numbers"])
                self.assertNotIn(key, config["selects"])
                for names in translations:
                    self.assertTrue(names[key]["name"])

    def test_absent_precise_price_registers_not_added(self):
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        for key in (
            "hybrid_electricity_high_tariff_precise_appliance",
            "hybrid_electricity_low_tariff_precise_backup",
            "hybrid_fossil_price_precise_appliance",
        ):
            self.assertNotIn(key, config["register_map"])

    def test_priority_zone_parameters_have_plain_language_help(self):
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        for platform, key in (
            ("sensors", "zone1_heating_curve_gradient"),
            ("sensors", "zone2_time_program_selected"),
            ("numbers", "zone2_dhw_comfort_setpoint"),
            ("selects", "zone3_control_mode"),
        ):
            with self.subTest(key=key):
                self.assertTrue(config[platform][key]["description_de"])


if __name__ == "__main__":
    unittest.main()
