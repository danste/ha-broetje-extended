"""Check user-facing IWR zone presentation without Home Assistant imports."""

import importlib.util
import unittest
from pathlib import Path

MODULE = (
    Path(__file__).resolve().parents[1]
    / "custom_components/broetje_heating/zone_display.py"
)
spec = importlib.util.spec_from_file_location("zone_display", MODULE)
zone_display = importlib.util.module_from_spec(spec)
spec.loader.exec_module(zone_display)


class ZoneDisplayTest(unittest.TestCase):
    def test_only_enabled_known_zone_functions_are_active(self):
        self.assertTrue(zone_display.zone_is_active(1, 1))
        self.assertTrue(zone_display.zone_is_active(3, 254))
        self.assertFalse(zone_display.zone_is_active(1, 0))
        self.assertFalse(zone_display.zone_is_active(254, 1))
        self.assertFalse(zone_display.zone_is_active(None, None))

    def test_labels_follow_detected_function(self):
        self.assertIn("direkter Heizkreis", zone_display.zone_label(1, 1, 1, german=True))
        self.assertIn("Warmwasserspeicher", zone_display.zone_label(2, 3, 254, german=True))
        self.assertIn("Mischer", zone_display.zone_label(3, 2, 2, german=True))
        self.assertEqual(
            zone_display.zone_label(1, 1, 1, german=True, alias="Erdgeschoss"),
            "Zone 1 – Erdgeschoss (direkter Heizkreis)",
        )

    def test_unrelated_zone_registers_are_hidden(self):
        self.assertFalse(zone_display.zone_entity_applicable("zone1_dhw_comfort_setpoint", 1))
        self.assertFalse(zone_display.zone_entity_applicable("zone2_heating_curve_gradient", 3))
        self.assertFalse(zone_display.zone_entity_applicable("zone3_swimming_pool_setpoint", 2))
        self.assertTrue(zone_display.zone_entity_applicable("zone2_dhw_comfort_setpoint", 3))
        self.assertTrue(zone_display.zone_entity_applicable("zone3_cooling_mixing_setpoint", 2))

    def test_video_parameters_are_selected_without_sweeping_all_diagnostics(self):
        self.assertTrue(zone_display.is_video_zone_parameter("zone1_max_preheat_time"))
        self.assertTrue(zone_display.is_video_zone_parameter("zone1_comfort_setpoint_1"))
        self.assertTrue(zone_display.is_video_zone_parameter("summer_winter_threshold"))
        self.assertFalse(zone_display.is_video_zone_parameter("zone1_swimming_pool_setpoint"))

    def test_fresh_setup_exposes_only_readable_relevant_values(self):
        keep = zone_display.should_expose_iwr_entity
        self.assertTrue(keep("zone1_heating_curve_gradient", 1, 1.2, False))
        self.assertFalse(keep("zone2_heating_curve_gradient", 3, 1.2, True))
        self.assertFalse(keep("zone1_heating_curve_gradient", 1, None, True))
        self.assertFalse(keep("zone1_function", 1, 1, False))
        self.assertFalse(keep("zone1_control_mode", 1, 255, True, enum_valid=False))
