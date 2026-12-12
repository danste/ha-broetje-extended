"""Focused checks for added read-only IWR entities without Home Assistant installed."""

import importlib.util
import json
import re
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
        cls.zone_display = load_module(
            "custom_components.broetje_heating.zone_display",
            COMPONENT / "zone_display.py",
        )

    def test_exact_addresses_scaling_and_no_write_entities(self):
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        expected = {
            "dhw_minimum_heating_time": (477, "uint8", 1),
            "dhw_maximum_production_time": (478, "uint8", 1),
            "backup_block_outdoor_temperature": (487, "int16", 0.01),
            "backup_stage_start_delay": (488, "uint16", 1),
            "quiet_mode_level": (490, "uint8", 1),
            "quiet_start_time": (491, "uint8", 1),
            "quiet_end_time": (492, "uint8", 1),
            "hybrid_mode_appliance": (464, "uint8", 1),
            "hybrid_mode_backup": (9221, "uint8", 1),
            "hybrid_boiler_efficiency_appliance": (471, "uint8", 1),
            "hybrid_primary_energy_cop_threshold_backup": (9229, "uint16", 0.01),
        }
        for key, (address, dtype, scale) in expected.items():
            with self.subTest(key=key):
                register = config["register_map"][key]
                self.assertEqual((register["address"], register["data_type"], register["scale"]), (address, dtype, scale))
                if key in {"backup_block_outdoor_temperature", "dhw_minimum_heating_time", "dhw_maximum_production_time", "backup_stage_start_delay"}:
                    self.assertTrue(register["writable"])
                    self.assertIn(key, config["numbers"])
                    self.assertNotIn(key, config["sensors"])
                elif key in {"quiet_mode_level", "quiet_start_time", "quiet_end_time"}:
                    self.assertTrue(register["writable"])
                    self.assertIn(key, config["selects"])
                    self.assertNotIn(key, config["sensors"])
                    self.assertNotIn(key, config["numbers"])
                else:
                    self.assertFalse(register["writable"])
                    self.assertIn(key, config["sensors"])
                    self.assertNotIn(key, config["numbers"])
                    self.assertNotIn(key, config["selects"])

    def test_all_new_entities_have_description_and_translation(self):
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        translations = [
            json.loads(path.read_text(encoding="utf-8"))["entity"]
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
                if key in {"backup_block_outdoor_temperature", "dhw_minimum_heating_time", "dhw_maximum_production_time", "backup_stage_start_delay"}:
                    self.assertTrue(config["register_map"][key]["writable"])
                    self.assertIn(key, config["numbers"])
                    self.assertNotIn(key, config["sensors"])
                elif key in {"quiet_mode_level", "quiet_start_time", "quiet_end_time"}:
                    self.assertTrue(config["register_map"][key]["writable"])
                    self.assertIn(key, config["selects"])
                    self.assertNotIn(key, config["sensors"])
                else:
                    self.assertFalse(config["register_map"][key]["writable"])
                    self.assertNotIn(key, config["numbers"])
                    self.assertNotIn(key, config["selects"])
                for names in translations:
                    platform = "select" if key in {"quiet_mode_level", "quiet_start_time", "quiet_end_time"} else "number" if key in {"backup_block_outdoor_temperature", "dhw_minimum_heating_time", "dhw_maximum_production_time", "backup_stage_start_delay"} else "sensor"
                    self.assertTrue(names[platform][key]["name"])

    def test_quiet_mode_clock_options_match_observed_words(self):
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        options = config["enum_maps"]["iwr_quiet_time"]
        self.assertEqual(len(options), 144)
        self.assertEqual(options[0], "00:00")
        self.assertEqual(options[36], "06:00")
        self.assertEqual(options[132], "22:00")
        self.assertEqual(options[143], "23:50")

    def test_unproven_hp068_read_only_and_mirrored_bank_hidden_by_default(self):
        classification = self.extra.IWR_VERIFIED_READ_CLASSIFICATION
        self.assertEqual(classification["hybrid_mode_appliance"], ("diagnostic", False))
        self.assertEqual(classification["hybrid_mode_backup"], ("diagnostic", True))
        for key, enabled in (("hybrid_boiler_efficiency_appliance", False), ("hybrid_boiler_efficiency_backup", True)):
            self.assertEqual(classification[key], ("diagnostic", enabled))
            self.assertFalse(self.extra.IWR_VERIFIED_READ_REGISTERS[key]["writable"])
            self.assertIn("ungeklärt", self.extra.IWR_VERIFIED_READ_SENSORS[key]["description_de"])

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
            ("selects", "zone2_time_program_selected"),
            ("numbers", "zone2_dhw_comfort_setpoint"),
            ("selects", "zone3_control_mode"),
        ):
            with self.subTest(key=key):
                self.assertTrue(config[platform][key]["description_de"])

    def test_hp000_is_identified_as_a_bounded_control(self):
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        key = "backup_block_outdoor_temperature"
        self.assertEqual(config["register_map"][key]["address"], 487)
        self.assertTrue(config["register_map"][key]["writable"])
        self.assertEqual(config["register_map"][key]["min"], -10.0)
        self.assertEqual(config["register_map"][key]["max"], 20.0)
        self.assertIn("HP000", config["numbers"][key]["description_de"])
        self.assertNotIn(key, config["sensors"])
        self.assertIn("keinen Ferienzeitraum", config["selects"]["zone1_control_mode"]["description_de"])

    def test_new_documented_controls_and_visible_warnings(self):
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        expected = {
            "dhw_minimum_heating_time": (0, 10),
            "dhw_maximum_production_time": (1, 10),
            "backup_stage_start_delay": (0, 600),
            "zone1_night_setback": (5.0, 30.0),
            "zone1_max_flow_setpoint": (7.0, 95.0),
            "zone2_dhw_hysteresis": (0.0, 40.0),
        }
        for key, bounds in expected.items():
            with self.subTest(key=key):
                register = config["register_map"][key]
                self.assertEqual((register["min"], register["max"]), bounds)
                self.assertTrue(register["writable"])
                self.assertIn(key, config["numbers"])
                self.assertNotIn(key, config["sensors"])
        self.assertEqual(
            config["register_map"]["zone3_max_flow_setpoint"]["max_by_zone_type"],
            {1: 90.0, 2: 95.0},
        )
        self.assertEqual(
            config["register_map"]["zone3_max_flow_setpoint"]["step_by_zone_type"],
            {1: 0.1, 2: 1.0},
        )
        for key in ("ch_enabled", "dhw_enabled", "force_summer_mode"):
            with self.subTest(key=key):
                self.assertIn(key, config["selects"])
                self.assertNotIn(key, config["sensors"])
                self.assertEqual(config["register_map"][key]["min"], 0)
                self.assertEqual(config["register_map"][key]["max"], 1)
                self.assertEqual(config["enum_maps"]["iwr_on_off"], {0: "off", 1: "on"})
                for path in (
                    COMPONENT / "strings.json",
                    COMPONENT / "translations" / "de.json",
                    COMPONENT / "translations" / "en.json",
                ):
                    names = json.loads(path.read_text(encoding="utf-8"))["entity"]["select"]
                    self.assertTrue(names[key]["name"])
        for key in ("zone1_heating_control_strategy", "zone3_heating_control_strategy"):
            self.assertIn(key, config["selects"])
            self.assertEqual(config["register_map"][key]["max"], 3)
            self.assertEqual(len(config["enum_maps"]["iwr_heating_control_strategy"]), 4)
        for platform in ("sensors", "binary_sensors", "numbers", "selects"):
            for key, entity in config[platform].items():
                with self.subTest(platform=platform, key=key):
                    self.assertTrue(entity.get("description_de"))
                    if platform in ("numbers", "selects"):
                        self.assertIn("WARNUNG:", entity["description_de"])

    def test_display_reviewed_parameters_have_visible_help(self):
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        for platform in ("sensors", "numbers", "selects"):
            for key, entity in config[platform].items():
                if self.zone_display.is_video_zone_parameter(key):
                    with self.subTest(key=key):
                        self.assertTrue(entity.get("description_de"))

    def test_time_registers_are_read_only_and_schedules_opt_in(self):
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        time_keys = [
            key for key in config["register_map"]
            if re.fullmatch(
                r"zone[123]_(?:program[1-4]_day[1-7]|holiday_start|holiday_end|temporary_mode_end)",
                key,
            )
        ]
        self.assertEqual(len(time_keys), 93)
        self.assertEqual(sum(config["entity_classification"][key][1] for key in time_keys), 9)
        for key in time_keys:
            self.assertTrue(config["sensors"][key]["description_de"])
            self.assertTrue(config["sensors"][key]["description_en"])
        for key, address, count, enabled in (
            ("zone1_holiday_start", 971, 3, True),
            ("zone2_holiday_end", 1486, 3, True),
            ("zone3_temporary_mode_end", 2002, 3, True),
            ("zone1_program1_day1", 689, 10, False),
            ("zone2_program4_day7", 1471, 10, False),
        ):
            with self.subTest(key=key):
                register = config["register_map"][key]
                self.assertEqual((register["address"], register["count"]), (address, count))
                self.assertFalse(register["writable"])
                self.assertIn(key, config["sensors"])
                self.assertEqual(config["entity_classification"][key], ("diagnostic", enabled))

    def test_all_additional_available_targets_are_read_only(self):
        registers, sensors, classification = self.iwr.build_additional_read_config([1, 2, 3])
        self.assertEqual(len(registers), 65)
        self.assertEqual(set(registers), set(sensors))
        self.assertEqual(set(registers), set(classification))
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        for key, register in registers.items():
            with self.subTest(key=key):
                self.assertFalse(register["writable"])
                self.assertIn(key, config["sensors"])
                self.assertNotIn(key, config["numbers"])
                self.assertNotIn(key, config["selects"])
                self.assertTrue(sensors[key]["name_de"])
                self.assertTrue(sensors[key]["description_de"])
        critical = [key for key, sensor in sensors.items() if sensor["criticality"]]
        self.assertEqual(len(critical), 20)
        self.assertTrue(all(not classification[key][1] for key in critical))
        self.assertEqual(registers["appliance_time"]["data_type"], "cia_time_of_day")
        self.assertEqual(registers["xlsx_s7_642"]["data_type"], "string")
        self.assertEqual(registers["xlsx_s7_2005"]["scale"], 0.01)

    def test_only_reviewed_controls_remain_editable(self):
        config = self.iwr.get_iwr_device_config(zones=[1, 2, 3])
        for platform in ("numbers", "selects"):
            for key, entity in config[platform].items():
                with self.subTest(key=key):
                    expected_class = "safety" if key in {
                        "ch_enabled", "dhw_enabled", "force_summer_mode"
                    } else "control"
                    self.assertEqual(entity["criticality"], expected_class)
                    self.assertTrue(config["register_map"][entity["register"]]["writable"])
        for key in (
            "zone2_dhw_antilegionella_setpoint",
            "zone2_dhw_calorifier_hysteresis",
            "zone1_room_temp_measured",
            "buffer_control_strategy",
        ):
            with self.subTest(key=key):
                self.assertIn(key, config["sensors"])
                self.assertNotIn(key, config["numbers"])
                self.assertNotIn(key, config["selects"])
                self.assertFalse(config["register_map"][key]["writable"])
                self.assertTrue(config["sensors"][key]["description_de"])
        self.assertEqual(
            config["sensors"]["zone2_dhw_antilegionella_setpoint"]["criticality"],
            "safety",
        )


if __name__ == "__main__":
    unittest.main()
