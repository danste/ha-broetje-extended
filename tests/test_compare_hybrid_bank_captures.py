"""Verify bank correlation never promotes a mirrored read to write authority."""

import importlib.util
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "tools" / "compare_hybrid_bank_captures.py"
spec = importlib.util.spec_from_file_location("compare_hybrid_bank_captures", SOURCE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class HybridBankComparisonTest(unittest.TestCase):
    def test_both_banks_follow_hmi_is_ambiguous(self):
        result = module.compare(
            "HP062", {465: 13, 9222: 13}, {465: 14, 9222: 14}, 13, 14
        )
        self.assertEqual(result["outcome"], "both_banks_follow_hmi_ambiguous")
        self.assertFalse(result["modbus_write_authority_proven"])

    def test_one_bank_tracks_hmi_but_write_authority_unproven(self):
        result = module.compare(
            "HP054", {472: 250, 9229: 250}, {472: 250, 9229: 260}, 2.5, 2.6
        )
        self.assertEqual(result["outcome"], "one_bank_follows_hmi_still_needs_write_verification")
        self.assertFalse(result["banks"]["appliance"]["tracks_hmi"])
        self.assertTrue(result["banks"]["hybrid"]["tracks_hmi"])
        self.assertFalse(result["modbus_write_authority_proven"])

    def test_missing_and_invalid_hmi_values_are_not_guessed(self):
        result = module.compare("HP062", {465: None, 9222: 13}, {465: None, 9222: None}, 13, 14)
        self.assertEqual(result["outcome"], "no_bank_proven_or_capture_incomplete")
        with self.assertRaises(ValueError):
            module.compare("HP062", {465: 13}, {465: 13}, 13, 13)
        with self.assertRaises(ValueError):
            module.raw_display_value(2.555, 0.01)

    def test_private_paths_only(self):
        with self.assertRaises(ValueError):
            module.private_path(Path(__file__))


if __name__ == "__main__":
    unittest.main()
