"""Small, explicit allowlist for ordinary IWR controls.

An HMI edit or a vendor R/W flag alone is not permission for a Modbus write.
Commissioning, protection, schedule-block and backup-bank settings stay read-only.
"""

from __future__ import annotations

import math
import re
from typing import Any

_ZONE_CONTROL_TYPES = {
    "control_mode": {1, 2, 3},
    "room_setpoint_manual": {1, 2},
    "time_program_selected": {1, 2, 3},
    "dhw_comfort_setpoint": {3},
    "dhw_reduced_setpoint": {3},
    "dhw_holiday_setpoint": {3},
    "night_setback": {1, 2},
    "max_flow_setpoint": {1, 2},
    "dhw_hysteresis": {3},
    "heating_control_strategy": {1, 2},
}
_STATIC_CONTROLS = {
    "dhw_eco_comfort_mode",
    "backup_block_outdoor_temperature",
    "dhw_minimum_heating_time",
    "dhw_maximum_production_time",
    "backup_stage_start_delay",
    "ch_enabled",
    "dhw_enabled",
    "force_summer_mode",
    "quiet_mode_level",
    "quiet_start_time",
    "quiet_end_time",
}
_ZONE_KEY = re.compile(r"zone([1-9][0-9]*)_(.+)")


def permitted_zone_types(register_key: str) -> set[int] | None:
    """Return allowed zone types, or None for a permitted static control."""
    if register_key in _STATIC_CONTROLS:
        return None
    match = _ZONE_KEY.fullmatch(register_key)
    if match:
        return _ZONE_CONTROL_TYPES.get(match.group(2))
    return None


def is_permitted_control(register_key: str) -> bool:
    """Whether the exact register belongs to the reviewed control set."""
    return register_key in _STATIC_CONTROLS or (
        (match := _ZONE_KEY.fullmatch(register_key)) is not None
        and match.group(2) in _ZONE_CONTROL_TYPES
    )


def zone_number(register_key: str) -> int | None:
    """Extract a zone number only from a reviewed zone-control key."""
    match = _ZONE_KEY.fullmatch(register_key)
    return int(match.group(1)) if match and is_permitted_control(register_key) else None


def validate_value(register_key: str, value: float, config: dict[str, Any]) -> int:
    """Validate a user value and return its exact, representable raw integer."""
    if not is_permitted_control(register_key) or not config.get("writable"):
        raise ValueError("Dieses Register ist nicht als HA-Bedienelement freigegeben")
    if config.get("type") != "holding" or config.get("count", 1) != 1:
        raise ValueError("Ungültiger Registertyp für ein Bedienelement")
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("Der Sollwert muss eine endliche Zahl sein")
    lower, upper = config.get("min"), config.get("max")
    if lower is None or upper is None or not lower <= value <= upper:
        raise ValueError("Sollwert außerhalb des freigegebenen Bereichs")
    step = config.get("step", 1)
    if step <= 0 or not math.isclose(value / step, round(value / step), abs_tol=1e-7):
        raise ValueError("Sollwert entspricht nicht der erlaubten Schrittweite")
    scale = config.get("scale", 1)
    raw = round(value / scale)
    if not math.isclose(raw * scale, value, abs_tol=1e-7):
        raise ValueError("Sollwert ist im Register nicht exakt darstellbar")
    dtype = config.get("data_type")
    limits = {
        "uint8": (0, 254),
        "uint16": (0, 65534),
        "int16": (-32767, 32767),
    }
    if dtype not in limits or not limits[dtype][0] <= raw <= limits[dtype][1]:
        raise ValueError("Sollwert überschreitet die Registerbreite")
    if register_key.endswith("control_mode") and raw not in {0, 1, 2}:
        raise ValueError("Unbekannte Betriebsart")
    if register_key.endswith("time_program_selected") and raw not in {0, 1, 2}:
        raise ValueError("Unbekanntes Zeitprogramm")
    if register_key == "dhw_eco_comfort_mode" and raw not in {0, 1}:
        raise ValueError("Unbekannte Warmwasser-Betriebsart")
    if register_key in {"ch_enabled", "dhw_enabled", "force_summer_mode"} and raw not in {0, 1}:
        raise ValueError("Unbekannter Schaltzustand")
    return raw & 0xFFFF if dtype == "int16" else raw


def validate_zone_value(
    register_key: str, value: float, config: dict[str, Any], zone_type: int
) -> int:
    """Apply live zone-type-specific bounds before a Modbus write."""
    max_by_type = config.get("max_by_zone_type")
    if not max_by_type:
        return validate_value(register_key, value, config)
    if zone_type not in max_by_type:
        raise ValueError("Heizkreistyp hat keinen freigegebenen Wertebereich")
    return validate_value(
        register_key,
        value,
        {
            **config,
            "max": max_by_type[zone_type],
            "step": config.get("step_by_zone_type", {}).get(
                zone_type, config.get("step", 1)
            ),
        },
    )
