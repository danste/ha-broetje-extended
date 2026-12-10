"""Synthetic, non-installation-specific tests for read-only time formats."""

import importlib.util
import json
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "broetje_heating"
spec = importlib.util.spec_from_file_location("iwr_time_formats_test", COMPONENT / "iwr_time_formats.py")
time_formats = importlib.util.module_from_spec(spec)
spec.loader.exec_module(time_formats)


def words(raw: bytes) -> list[int]:
    return [int.from_bytes(raw[index : index + 2], "big") for index in range(0, len(raw), 2)]


class IwrTimeFormatsTest(unittest.TestCase):
    def test_cia_time_of_day_and_empty_blocks(self):
        target = datetime(2026, 1, 2, 9, 15, 30)
        days = (target - datetime(1984, 1, 1)).days
        milliseconds = (target.hour * 3600 + target.minute * 60 + target.second) * 1000
        raw = milliseconds.to_bytes(4, "little") + days.to_bytes(2, "little")
        self.assertEqual(time_formats.decode_cia_time_of_day(words(raw)), "2026-01-02 09:15:30.000")
        self.assertIsNone(time_formats.decode_cia_time_of_day([0, 0, 0]))
        self.assertIsNone(time_formats.decode_cia_time_of_day([0xFFFF] * 3))
        self.assertIsNone(time_formats.decode_cia_time_of_day(words((86_400_000).to_bytes(4, "little") + b"\x01\x00")))
        self.assertIsNone(time_formats.decode_cia_time_of_day([1, 2]))

    def test_schedule_switches_empty_and_unknown_codes(self):
        raw = bytes([2, 0xC8, 0x10, 36, 0xA0, 0, 132]) + b"\xFF" * 13
        self.assertEqual(
            time_formats.decode_day_schedule(words(raw)),
            "06:00 Heizen/Kühlen: Komfort; 22:00 Warmwasser-Vorrang: Eco",
        )
        self.assertIn("Heating/cooling", time_formats.decode_day_schedule(words(raw), "en"))
        self.assertIsNone(time_formats.decode_day_schedule(words(b"\xFF" * 19 + b"\x00")))
        self.assertIsNone(time_formats.decode_day_schedule(words(bytes([7]) + b"\x00" * 19)))
        self.assertIsNone(time_formats.decode_day_schedule(words(bytes([2, 0, 0, 36, 0, 0, 36]) + b"\x00" * 13)))
        unknown = bytes([1, 0xE6, 0xAA, 12]) + b"\x00" * 16
        self.assertEqual(time_formats.decode_day_schedule(words(unknown)), "02:00 0xE6: 0xAA")
        six = bytes([6] + [value for step in (0, 12, 24, 36, 48, 60) for value in (0xA0, 0x10, step)] + [0])
        self.assertLessEqual(len(time_formats.decode_day_schedule(words(six))), 255)

    def test_time_sensor_translations_exist(self):
        for path in (
            COMPONENT / "strings.json",
            COMPONENT / "translations" / "de.json",
            COMPONENT / "translations" / "en.json",
        ):
            translated = json.loads(path.read_text(encoding="utf-8"))["entity"]["sensor"]
            for key in ("zone_holiday_start", "zone_holiday_end", "zone_temporary_mode_end", "zone_schedule_monday", "zone_schedule_sunday"):
                self.assertIn(key, translated)


if __name__ == "__main__":
    unittest.main()
