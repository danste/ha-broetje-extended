"""User-facing IWR zone names and conservative type applicability."""

from __future__ import annotations

import re

KNOWN_ZONE_TYPES = frozenset({1, 2, 3, 4, 5})
_ZONE_KEY = re.compile(r"zone([1-9][0-9]*)_(.+)")
VIDEO_ZONE_SUFFIXES = frozenset({
    "control_mode", "time_program_selected", "room_setpoint_manual",
    "heating_curve_gradient", "heating_curve_footpoint", "heating_curve_footpoint_night",
    "heating_control_strategy", "max_flow_setpoint", "fixed_flow_setpoint",
    "night_setback", "holiday_setpoint", "temporary_setpoint",
    "max_preheat_time", "pump_post_run", "dhw_comfort_setpoint",
    "cooling_night_setback", "cooling_mixing_setpoint",
    "dhw_reduced_setpoint", "dhw_holiday_setpoint", "dhw_antilegionella_setpoint",
    "dhw_calorifier_hysteresis", "dhw_hysteresis",
    "dhw_calorifier_offset", "dhw_calorifier_raise",
})
VIDEO_STATIC_KEYS = frozenset({
    "summer_winter_threshold", "frost_protection_threshold", "force_summer_mode",
})


def zone_is_active(zone_type: int | None, function: int | None) -> bool:
    """Require both a known zone type and an enabled function."""
    return zone_type in KNOWN_ZONE_TYPES and function not in (None, 0, 255)


def is_video_zone_parameter(entity_key: str) -> bool:
    """Whether the zone scalar belongs to the reviewed display menus."""
    match = _ZONE_KEY.fullmatch(entity_key)
    return entity_key in VIDEO_STATIC_KEYS or (
        match is not None and (
            match.group(2) in VIDEO_ZONE_SUFFIXES
            or match.group(2).startswith(("comfort_setpoint_", "cooling_room_setpoint_"))
        )
    )


def zone_label(
    number: int, zone_type: int, function: int, *, german: bool,
    alias: str | None = None,
) -> str:
    """Describe a detected zone without assuming an installation-specific alias."""
    if zone_type == 3:
        purpose = "Warmwasserspeicher" if german else "domestic hot water tank"
    elif zone_type in (1, 2):
        if function == 2:
            purpose = "Mischer-Heizkreis" if german else "mixed heating circuit"
        elif function == 1:
            purpose = "direkter Heizkreis" if german else "direct heating circuit"
        else:
            purpose = "Heiz-/Kühlkreis" if german else "heating/cooling circuit"
    elif zone_type == 4:
        purpose = "Prozesswärme" if german else "process heat"
    elif zone_type == 5:
        purpose = "Schwimmbad" if german else "swimming pool"
    else:
        purpose = "nicht eindeutig erkannt" if german else "not clearly identified"
    if alias:
        return f"Zone {number} – {alias} ({purpose})"
    return f"Zone {number} – {purpose}"


def zone_entity_applicable(entity_key: str, zone_type: int) -> bool:
    """Reject register families that cannot belong to this type of zone."""
    match = _ZONE_KEY.fullmatch(entity_key)
    if match is None or zone_type not in KNOWN_ZONE_TYPES:
        return match is None
    suffix = match.group(2)
    if suffix.startswith("dhw_"):
        return zone_type == 3
    if suffix.startswith("swimming_pool_"):
        return zone_type == 5
    if suffix.startswith("process_heat_"):
        return zone_type == 4
    if zone_type == 3:
        return not suffix.startswith((
            "room_", "comfort_setpoint_", "night_", "cooling_", "heating_",
            "fixed_flow_", "flow_", "max_flow_", "mixer_", "max_preheat_",
        ))
    if zone_type == 1 and suffix.startswith("cooling_"):
        return False
    return zone_type in (1, 2)


def should_expose_iwr_entity(
    entity_key: str,
    zone_type: int | None,
    value: object,
    enabled_by_default: bool,
    *,
    enum_valid: bool = True,
) -> bool:
    """Filter a fresh setup using type, read result and display relevance."""
    if value is None or not enum_valid:
        return False
    if _ZONE_KEY.fullmatch(entity_key) and (
        zone_type not in KNOWN_ZONE_TYPES
        or not zone_entity_applicable(entity_key, zone_type)
    ):
        return False
    return enabled_by_default or is_video_zone_parameter(entity_key)
