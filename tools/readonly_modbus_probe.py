"""Conservative, read-only GTW-08 Modbus TCP register inventory.

Only Modbus function 0x03 (read holding registers) and 0x04 (read input
registers) are implemented. No Home Assistant imports or writes are needed.
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import socket
import struct
import sys
import time
import types
from datetime import UTC, datetime
from pathlib import Path

from source_catalog import load_xlsx_catalog

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = ROOT / "custom_components" / "broetje_heating"


def load_catalog(zones: list[int]) -> list[dict]:
    """Load exactly the register definitions used by the integration, without HA."""
    for name, path in (
        ("broetje_probe", DOMAIN),
        ("broetje_probe.devices", DOMAIN / "devices"),
    ):
        module = types.ModuleType(name)
        module.__path__ = [str(path)]
        sys.modules[name] = module
    for name, path in (
        ("broetje_probe.const", DOMAIN / "const.py"),
        ("broetje_probe.devices.iwr", DOMAIN / "devices" / "iwr.py"),
    ):
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    from broetje_probe.devices.iwr import get_iwr_device_config

    config = get_iwr_device_config(zones=zones)
    descriptions = {}
    for platform in ("sensors", "binary_sensors", "numbers", "selects"):
        for entity in config[platform].values():
            if description := entity.get("description_en"):
                descriptions.setdefault(entity["register"], description)
    platforms = {key: set() for key in config["register_map"]}
    for platform in ("sensors", "binary_sensors", "numbers", "selects"):
        for definition in config[platform].values():
            platforms[definition["register"]].add(platform)
    for definition in config["climates"].values():
        for field in ("temperature_register", "setpoint_register", "control_mode_register", "heating_mode_register"):
            platforms[definition[field]].add("climates")
    entries = []
    for key, definition in config["register_map"].items():
        kind = definition["type"]
        if kind not in ("holding", "input"):
            continue
        entries.append(
            {
                "key": key,
                "address": definition["address"],
                "count": definition.get("count", 1),
                "type": kind,
                "data_type": definition.get("data_type", "int16"),
                "scale": definition.get("scale", 1),
                "platforms": sorted(platforms[key]),
                "writable_in_code": bool(definition.get("writable")),
                "description": descriptions.get(key, ""),
            }
        )
    return sorted(entries, key=lambda row: (row["type"], row["address"], row["key"]))


def load_source_extras(zones: list[int]) -> list[dict]:
    """High-priority registers in the bundled XLSX but absent from code/CSV."""
    with (ROOT / "tools/source_extra_registers.csv").open(encoding="utf-8", newline="") as handle:
        entries = [
            {
                "key": row["key"],
                "address": int(row["address"]),
                "count": int(row["count"]),
                "type": row["type"],
                "data_type": row["data_type"],
                "scale": 1,
                "platforms": [],
                "writable_in_code": False,
                "source": row["source"],
                "description": row.get("description") or "",
            }
            for row in csv.DictReader(handle)
        ]
    # XLSX sheet 7: 20-byte schedule/day = 10 Modbus registers; 6-byte
    # timestamp = 3 registers. Zone banks are separated by 512 addresses.
    for zone in zones:
        offset = (zone - 1) * 512
        for program, base in ((1, 689), (2, 759), (3, 829), (4, 899)):
            for day in range(7):
                entries.append({"key": f"zone{zone}_program{program}_day{day + 1}", "address": base + offset + day * 10, "count": 10, "type": "holding", "data_type": "octets", "scale": 1, "platforms": [], "writable_in_code": False, "source": "xlsx-sheet7"})
        for name, address in (("holiday_start", 971), ("holiday_end", 974), ("temporary_mode_end", 978)):
            entries.append({"key": f"zone{zone}_{name}", "address": address + offset, "count": 3, "type": "holding", "data_type": "octets", "scale": 1, "platforms": [], "writable_in_code": False, "source": "xlsx-sheet7"})
    code_covered = {
        (row["type"], row["address"], row["count"])
        for row in load_catalog(zones)
    }
    entries = [
        row for row in entries
        if (row["type"], row["address"], row["count"]) not in code_covered
    ]
    xlsx_rows = load_xlsx_catalog(zones)
    details = {(row["source"], row["address"], row["count"]): row for row in xlsx_rows}
    for row in entries:
        source_row = details.get((row["source"], row["address"], row["count"]))
        if source_row:
            for field in ("description", "documented_access", "present_from_version"):
                row[field] = source_row[field]
    covered = code_covered | {
        (row["type"], row["address"], row["count"]) for row in entries
    }
    for row in xlsx_rows:
        identity = (row["type"], row["address"], row["count"])
        if identity not in covered:
            entries.append(row)
            covered.add(identity)
    return sorted(entries, key=lambda row: (row["type"], row["address"], row["key"]))


def read_registers(sock: socket.socket, transaction: int, unit: int, row: dict) -> dict:
    """Issue one explicitly whitelisted Modbus read request."""
    function = {"holding": 3, "input": 4}[row["type"]]
    request = struct.pack(">HHHBBHH", transaction, 0, 6, unit, function, row["address"], row["count"])
    sock.sendall(request)
    header = receive_exact(sock, 7)
    response_id, protocol, length, response_unit = struct.unpack(">HHHB", header)
    if (response_id, protocol, response_unit) != (transaction, 0, unit) or length < 2 or length > 253:
        raise ValueError("Invalid Modbus response header")
    payload = receive_exact(sock, length - 1)
    if payload[0] == function | 0x80:
        return {"status": "exception", "exception_code": payload[1] if len(payload) > 1 else None}
    if payload[0] != function or len(payload) != 2 + row["count"] * 2 or payload[1] != row["count"] * 2:
        raise ValueError("Invalid Modbus read response")
    words = list(struct.unpack(">" + "H" * row["count"], payload[2:]))
    return {"status": classify_words(row["data_type"], words), "raw_words": words}


def classify_words(data_type: str, words: list[int]) -> str:
    """Classify transport-valid words without claiming semantic availability."""
    if all(word == 0xFFFF for word in words):
        return "sentinel"
    if data_type in ("uint8", "int8", "enum8") and words == [0xFF]:
        return "sentinel"
    if data_type == "int8" and words == [0x80]:
        return "sentinel"
    if data_type == "int16" and words == [0x8000]:
        return "sentinel"
    if data_type == "int32" and words == [0x8000, 0x0000]:
        return "sentinel"
    return "available"


def receive_exact(sock: socket.socket, count: int) -> bytes:
    result = bytearray()
    while len(result) < count:
        chunk = sock.recv(count - len(result))
        if not chunk:
            raise ConnectionError("Modbus connection closed")
        result.extend(chunk)
    return bytes(result)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", help="Gateway host; required only with --execute")
    parser.add_argument("--port", type=int, default=502)
    parser.add_argument("--unit-id", type=int, required=False, help="Modbus unit ID; required with --execute")
    parser.add_argument("--zones", nargs="+", type=int, default=[1], help="Configured zones (1-12)")
    parser.add_argument("--delay", type=float, default=0.5, help="Minimum seconds between requests (>=0.2)")
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--max-probes", type=int, default=50, help="0 means all selected registers")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--match", help="Probe only register keys containing this substring")
    selection.add_argument("--keys", nargs="+", help="Probe only these exact register keys")
    parser.add_argument("--catalog", choices=("code", "source-extras", "all"), default="all")
    parser.add_argument("--output", type=Path, help="Private JSON result file; required with --execute")
    parser.add_argument("--execute", action="store_true", help="Actually issue read requests; otherwise show a plan")
    args = parser.parse_args()
    if not set(args.zones) <= set(range(1, 13)) or not args.zones:
        parser.error("--zones must contain values 1-12")
    if args.delay < 0.2 or args.timeout <= 0 or args.max_probes < 0 or not 1 <= args.port <= 65535:
        parser.error("Invalid port, delay, timeout or max-probes")
    catalog = []
    if args.catalog in ("code", "all"):
        catalog.extend(load_catalog(sorted(set(args.zones))))
    if args.catalog in ("source-extras", "all"):
        catalog.extend(load_source_extras(sorted(set(args.zones))))
    catalog.sort(key=lambda row: (row["type"], row["address"], row["key"]))
    if args.match:
        catalog = [row for row in catalog if args.match.lower() in row["key"].lower()]
    if args.keys:
        requested = set(args.keys)
        found = {row["key"] for row in catalog}
        if missing := requested - found:
            parser.error(f"Unknown register key(s): {', '.join(sorted(missing))}")
        catalog = [row for row in catalog if row["key"] in requested]
    if args.max_probes:
        catalog = catalog[: args.max_probes]
    if not args.execute:
        print(json.dumps({"mode": "plan_only", "count": len(catalog), "registers": catalog}, indent=2))
        return 0
    if not args.host or args.unit_id is None or not 1 <= args.unit_id <= 247 or not args.output:
        parser.error("--execute requires --host, --unit-id (1-247), and --output")
    private_dir = (ROOT / "diagnostics").resolve()
    if not args.output.resolve().is_relative_to(private_dir):
        parser.error("--output must be inside the git-ignored diagnostics/ directory")
    if args.output.exists():
        parser.error("Output already exists; choose a fresh private path")
    results = []
    # One TCP connection, one outstanding request, bounded pace. Stop on transport
    # failure rather than retrying aggressively against a shared HA gateway.
    try:
        with socket.create_connection((args.host, args.port), timeout=args.timeout) as sock:
            sock.settimeout(args.timeout)
            for index, row in enumerate(catalog, start=1):
                if index > 1:
                    time.sleep(args.delay)
                try:
                    outcome = read_registers(sock, index, args.unit_id, row)
                except (OSError, ValueError) as error:
                    results.append({**row, "status": "transport_error", "error": type(error).__name__})
                    break
                results.append({**row, **outcome})
    except OSError as error:
        print(f"Connection failed: {type(error).__name__}", file=sys.stderr)
        return 2
    # Deliberately omit host, port and unit ID from the report; raw values may
    # still contain installation-specific information and must remain private.
    report = {"timestamp_utc": datetime.now(UTC).isoformat(), "zones": sorted(set(args.zones)), "planned": len(catalog), "completed": len(results), "results": results}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    successful = sum(row["status"] in ("available", "sentinel", "exception") for row in results)
    print(f"Saved {len(results)} attempts ({successful} Modbus responses) to {args.output}")
    return 0 if successful == len(catalog) else 2


if __name__ == "__main__":
    raise SystemExit(main())
