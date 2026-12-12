"""Compare two private read-only GTW-08 captures around an HMI edit.

This tool never connects to the gateway and never writes a Modbus register.
It identifies which documented bank followed a change made at the appliance
display; matching both banks does not establish Modbus write authority.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = (ROOT / "diagnostics").resolve()
HYBRID_REGISTERS = {
    "HP061": (464, 9221, 1),
    "HP062": (465, 9222, 1),
    "HP063": (466, 9223, 1),
    "HP064": (467, 9224, 1),
    "HP065": (468, 9225, 1),
    "HP066": (469, 9226, 1),
    "HP067": (470, 9227, 1),
    "HP068": (471, 9228, 1),  # HMI percentage, not a fraction
    "HP054": (472, 9229, 0.01),
}


def private_path(path: Path) -> Path:
    """Keep raw bus values exclusively in git-ignored diagnostics/."""
    resolved = path.resolve()
    if not resolved.is_relative_to(PRIVATE):
        raise ValueError("All input and output paths must be inside diagnostics/")
    return resolved


def load_words(path: Path, addresses: tuple[int, int]) -> dict[int, int | None]:
    """Read exact one-word holding responses, rejecting contradictory aliases."""
    capture = json.loads(private_path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(capture, dict) or not isinstance(capture.get("results"), list):
        raise TypeError("Unsupported read-only capture format")
    words: dict[int, int | None] = {address: None for address in addresses}
    for row in capture["results"]:
        address = row.get("address")
        if address not in words or row.get("type") != "holding" or row.get("count") != 1:
            continue
        value = row.get("raw_words")
        if row.get("status") != "available" or not isinstance(value, list) or len(value) != 1:
            continue
        if not isinstance(value[0], int) or not 0 <= value[0] <= 0xFFFF:
            continue
        if words[address] is not None and words[address] != value[0]:
            raise ValueError(f"Conflicting responses for register {address}")
        words[address] = value[0]
    return words


def raw_display_value(value: float, scale: float) -> int:
    """Convert an exact HMI setting to its documented one-word value."""
    if not math.isfinite(value):
        raise ValueError("Display values must be finite")
    raw = round(value / scale)
    if not 0 <= raw <= 0xFFFE or not math.isclose(raw * scale, value, abs_tol=1e-8):
        raise ValueError("Display value is not exactly representable")
    return raw


def compare(
    parameter: str, before: dict[int, int | None], after: dict[int, int | None],
    before_display: float, after_display: float,
) -> dict:
    """Classify observed correlation, never claiming Modbus write authority."""
    appliance, hybrid, scale = HYBRID_REGISTERS[parameter]
    expected_before = raw_display_value(before_display, scale)
    expected_after = raw_display_value(after_display, scale)
    if expected_before == expected_after:
        raise ValueError("Choose two different HMI settings")
    banks = {}
    for name, address in (("appliance", appliance), ("hybrid", hybrid)):
        old, new = before.get(address), after.get(address)
        banks[name] = {
            "address": address,
            "before_raw": old,
            "after_raw": new,
            "tracks_hmi": old == expected_before and new == expected_after,
        }
    matches = [name for name, item in banks.items() if item["tracks_hmi"]]
    outcome = "both_banks_follow_hmi_ambiguous" if len(matches) == 2 else (
        "one_bank_follows_hmi_still_needs_write_verification" if matches else
        "no_bank_proven_or_capture_incomplete"
    )
    return {
        "parameter": parameter,
        "before_display": before_display,
        "after_display": after_display,
        "banks": banks,
        "outcome": outcome,
        "modbus_write_authority_proven": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--parameter", choices=sorted(HYBRID_REGISTERS), required=True)
    parser.add_argument("--before-display", type=float, required=True)
    parser.add_argument("--after-display", type=float, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = private_path(args.output)
    if output.exists():
        parser.error("Output already exists; choose a fresh private path")
    addresses = HYBRID_REGISTERS[args.parameter][:2]
    report = compare(
        args.parameter,
        load_words(args.before, addresses),
        load_words(args.after, addresses),
        args.before_display, args.after_display,
    )
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Private comparison saved: {output}")
    print(f"Outcome: {report['outcome']}; Modbus write authority remains unproven")


if __name__ == "__main__":
    main()
