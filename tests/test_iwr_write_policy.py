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


if __name__ == "__main__":
    unittest.main()
