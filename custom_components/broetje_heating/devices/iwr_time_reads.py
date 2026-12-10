"""Read-only GTW-08 holiday timestamps and opt-in daily program sensors."""

from __future__ import annotations

from typing import Any, Final

from ..const import REG_HOLDING

ZONE_OFFSET: Final = 512
WEEKDAYS: Final = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
WEEKDAYS_DE: Final = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
PROGRAM_BASES: Final = (689, 759, 829, 899)
HOLIDAY_FIELDS: Final = {
    "holiday_start": (971, "Beginn der eingestellten Ferienphase in der lokalen Gerätezeit."),
    "holiday_end": (974, "Ende der eingestellten Ferienphase in der lokalen Gerätezeit."),
    "temporary_mode_end": (978, "Ende einer vorübergehenden Änderung der Zonen-Betriebsart in lokaler Gerätezeit."),
}
HOLIDAY_DESCRIPTIONS_EN: Final = {
    "holiday_start": "Start of the configured holiday period in device-local time.",
    "holiday_end": "End of the configured holiday period in device-local time.",
    "temporary_mode_end": "End of a temporary zone mode in device-local time.",
}


def build_time_read_config(
    zones: list[int],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, tuple[str, bool]]]:
    """Return register, sensor and classification maps for selected zones."""
    registers: dict[str, dict[str, Any]] = {}
    sensors: dict[str, dict[str, Any]] = {}
    classification: dict[str, tuple[str, bool]] = {}
    for zone in zones:
        if not 1 <= zone <= 12:
            raise ValueError(f"Invalid IWR zone: {zone}")
        offset = (zone - 1) * ZONE_OFFSET
        for field, (base, description) in HOLIDAY_FIELDS.items():
            key = f"zone{zone}_{field}"
            registers[key] = {
                "address": base + offset,
                "type": REG_HOLDING,
                "count": 3,
                "data_type": "cia_time_of_day",
                "writable": False,
            }
            sensors[key] = {
                "register": key,
                "translation_key": f"zone_{field}",
                "zone_number": zone,
                "description_de": description + " Ein leerer Zeitstempel wird nicht als Datum angezeigt.",
                "description_en": HOLIDAY_DESCRIPTIONS_EN[field] + " Empty timestamps are unavailable.",
                "icon": "mdi:calendar-clock",
            }
            classification[key] = ("diagnostic", True)
        for program, base in enumerate(PROGRAM_BASES, start=1):
            for day, weekday in enumerate(WEEKDAYS, start=1):
                key = f"zone{zone}_program{program}_day{day}"
                registers[key] = {
                    "address": base + offset + (day - 1) * 10,
                    "type": REG_HOLDING,
                    "count": 10,
                    "data_type": "day_schedule",
                    "writable": False,
                }
                sensors[key] = {
                    "register": key,
                    "translation_key": f"zone_schedule_{weekday}",
                    "zone_number": zone,
                    "program_number": program,
                    "description_de": (
                        f"Schaltzeiten und Sollwert-Aktivitäten für Programm {program} am "
                        f"{WEEKDAYS_DE[day - 1]}. Programme 1–3 sind Heizprogramme, Programm 4 ist das "
                        "Kühlprogramm; eine leere Antwort zeigt keinen gültigen Tagesplan."
                    ),
                    "description_en": (
                        f"Switch times and setpoint activities for program {program} on "
                        f"{weekday}. Programs 1–3 are heating schedules; program 4 is "
                        "the cooling schedule. An empty response has no valid day plan."
                    ),
                    "icon": "mdi:calendar-clock",
                }
                # Opt-in: enabling every day would add 28 ten-word reads per
                # zone to each polling cycle.
                classification[key] = ("diagnostic", False)
    return registers, sensors, classification
