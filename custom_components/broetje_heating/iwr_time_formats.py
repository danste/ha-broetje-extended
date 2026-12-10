"""Read-only GTW-08 time format decoders.

Word bytes retain their documented MSB/LSB order. Multi-byte CiA 301 fields
inside the six-byte timestamp use little-endian encoding. No encoder or Modbus
write operation is provided.
"""

from __future__ import annotations

from datetime import datetime, timedelta


def _wire_bytes(words: list[int], expected: int) -> bytes | None:
    if len(words) != expected or any(not 0 <= word <= 0xFFFF for word in words):
        return None
    return b"".join(word.to_bytes(2, "big") for word in words)


def decode_cia_time_of_day(words: list[int]) -> str | None:
    """Return a device-local date/time, or None for empty/invalid data.

    CiA 301 TIME_OF_DAY: 28-bit milliseconds after midnight, four reserved
    bits, then unsigned days since 1984-01-01. The device does not provide a
    timezone, so this intentionally is not a HA timestamp device class.
    """
    raw = _wire_bytes(words, 3)
    if raw is None or raw in (bytes(6), bytes([0xFF]) * 6):
        return None
    milliseconds_field = int.from_bytes(raw[:4], "little")
    milliseconds = milliseconds_field & 0x0FFFFFFF
    days = int.from_bytes(raw[4:], "little")
    if milliseconds_field >> 28 or milliseconds >= 86_400_000:
        return None
    moment = datetime(1984, 1, 1) + timedelta(days=days, milliseconds=milliseconds)
    return moment.isoformat(sep=" ", timespec="milliseconds")


_ACTIVITY_DE = {0xC8: "Heizen/Kühlen", 0x00: "Warmwasser", 0xA0: "Warmwasser-Vorrang"}
_ACTIVITY_EN = {0xC8: "Heating/cooling", 0x00: "Hot water", 0xA0: "Hot-water priority"}
_SETPOINT_DE = {0x00: "Eco", 0x10: "Komfort", 0x20: "Abwesend", 0x30: "Morgen", 0x40: "Abend"}
_SETPOINT_EN = {0x00: "Eco", 0x10: "Comfort", 0x20: "Away", 0x30: "Morning", 0x40: "Evening"}


def decode_day_schedule(words: list[int], language: str = "de") -> str | None:
    """Decode one 20-byte day block without interpreting unknown marker bytes.

    Byte 0 is the number of switches (0..6); each switch is activity,
    setpoint and 10-minute step from local midnight. Unknown activity or
    setpoint codes remain visible numerically instead of failing setup.
    """
    raw = _wire_bytes(words, 10)
    if raw is None or raw == bytes([0xFF]) * 19 + b"\x00" or raw == bytes([0xFF]) * 20:
        return None
    count = raw[0]
    if count > 6:
        return None
    if count == 0:
        return "No switches" if language.startswith("en") else "Keine Schaltzeiten"
    activities = _ACTIVITY_EN if language.startswith("en") else _ACTIVITY_DE
    setpoints = _SETPOINT_EN if language.startswith("en") else _SETPOINT_DE
    slots: list[str] = []
    previous_step = -1
    for index in range(count):
        activity, setpoint, step = raw[1 + 3 * index : 4 + 3 * index]
        if step > 143 or step <= previous_step:
            return None
        previous_step = step
        clock = f"{step // 6:02d}:{(step % 6) * 10:02d}"
        activity_name = activities.get(activity, f"0x{activity:02X}")
        setpoint_name = setpoints.get(setpoint, f"0x{setpoint:02X}")
        slots.append(f"{clock} {activity_name}: {setpoint_name}")
    return "; ".join(slots)
