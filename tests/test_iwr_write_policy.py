"""Check IWR write boundaries without connecting to a heating system."""

import importlib.util
import unittest
from pathlib import Path

POLICY = (
    Path(__file__).resolve().parents[1]
    / "custom_components/broetje_heating/iwr_write_policy.py"
)
spec = importlib.util.spec_from_file_location("iwr_write_policy", POLICY)
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


class IwrWritePolicyTest(unittest.TestCase):
    def test_exact_allowlist_and_zone_types(self):
        self.assertTrue(policy.is_permitted_control("backup_block_outdoor_temperature"))
        self.assertIsNone(policy.permitted_zone_types("backup_block_outdoor_temperature"))
        self.assertTrue(policy.is_permitted_control("zone2_dhw_comfort_setpoint"))
        self.assertEqual(policy.permitted_zone_types("zone2_dhw_comfort_setpoint"), {3})
        self.assertEqual(
            policy.permitted_zone_types("zone3_room_setpoint_manual"), {1, 2}
        )
        self.assertEqual(
            policy.permitted_zone_types("zone2_time_program_selected"), {1, 2, 3}
        )
        for key in (
            "zone2_dhw_antilegionella_setpoint",
            "zone1_room_temp_measured",
            "zone3_holiday_start",
            "hybrid_mode_appliance",
            "buffer_control_strategy",
            "zone0_control_mode",
        ):
            with self.subTest(key=key):
                self.assertFalse(policy.is_permitted_control(key))

    def test_bounds_step_width_and_exact_scaling(self):
        config = {
            "type": "holding",
            "count": 1,
            "writable": True,
            "data_type": "uint16",
            "scale": 0.01,
            "min": 10.0,
            "max": 80.0,
            "step": 0.5,
        }
        key = "zone2_dhw_comfort_setpoint"
        self.assertEqual(policy.validate_value(key, 55.0, config), 5500)
        for value in (9.5, 80.5, 55.1, float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                policy.validate_value(key, value, config)
        with self.assertRaises(ValueError):
            policy.validate_value(key, 55.0, {**config, "writable": False})
        with self.assertRaises(ValueError):
            policy.validate_value(key, 55.0, {**config, "scale": 0.03})
        with self.assertRaises(ValueError):
            policy.validate_value(key, 55.0, {**config, "data_type": "uint8"})

    def test_hp000_signed_encoding_and_range(self):
        config = {
            "type": "holding", "count": 1, "writable": True,
            "data_type": "int16", "scale": 0.01,
            "min": -10.0, "max": 20.0, "step": 0.1,
        }
        key = "backup_block_outdoor_temperature"
        self.assertEqual(policy.validate_value(key, -10.0, config), 64536)
        self.assertEqual(policy.validate_value(key, -0.5, config), 65486)
        self.assertEqual(policy.validate_value(key, 12.0, config), 1200)
        self.assertEqual(policy.validate_value(key, 20.0, config), 2000)
        for value in (-10.1, 20.1, 12.05):
            with self.subTest(value=value), self.assertRaises(ValueError):
                policy.validate_value(key, value, config)

    def test_quiet_mode_time_boundaries(self):
        config = {
            "type": "holding", "count": 1, "writable": True,
            "data_type": "uint8", "scale": 1,
            "min": 0, "max": 143, "step": 1,
        }
        self.assertEqual(policy.validate_value("quiet_start_time", 132, config), 132)
        self.assertEqual(policy.validate_value("quiet_end_time", 36, config), 36)
        for value in (-1, 144, 36.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                policy.validate_value("quiet_start_time", value, config)

    def test_mixed_circuit_display_bounds_do_not_expand_direct_circuit(self):
        config = {
            "type": "holding", "count": 1, "writable": True,
            "data_type": "uint16", "scale": 0.01,
            "min": 7.0, "max": 95.0, "step": 0.1,
            "max_by_zone_type": {1: 90.0, 2: 95.0},
            "step_by_zone_type": {1: 0.1, 2: 1.0},
        }
        key = "zone3_max_flow_setpoint"
        self.assertEqual(policy.validate_zone_value(key, 90.0, config, 1), 9000)
        self.assertEqual(policy.validate_zone_value(key, 95.0, config, 2), 9500)
        for value, zone_type in ((90.1, 1), (95.1, 2), (94.5, 2)):
            with self.subTest(value=value, zone_type=zone_type), self.assertRaises(ValueError):
                policy.validate_zone_value(key, value, config, zone_type)

    def test_additional_allowlist_is_exact(self):
        for key in (
            "dhw_minimum_heating_time", "dhw_maximum_production_time",
            "backup_stage_start_delay", "zone1_night_setback",
            "zone1_max_flow_setpoint", "zone2_dhw_hysteresis",
            "ch_enabled", "dhw_enabled", "force_summer_mode",
            "zone1_heating_control_strategy",
        ):
            self.assertTrue(policy.is_permitted_control(key))
        self.assertEqual(policy.permitted_zone_types("zone1_max_flow_setpoint"), {1, 2})
        self.assertEqual(policy.permitted_zone_types("zone2_dhw_hysteresis"), {3})
        for key in ("zone1_holiday_start", "zone2_dhw_antilegionella_setpoint", "hybrid_mode_appliance"):
            self.assertFalse(policy.is_permitted_control(key))


if __name__ == "__main__":
    unittest.main()
