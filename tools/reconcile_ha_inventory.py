"""Compare a private read-only HA entity snapshot with the IWR register map.

Recorder values are historical evidence only; this does not establish that a
register is currently readable from the bus. Output stays under diagnostics/.
"""

import argparse
import csv
import json
from pathlib import Path

from readonly_modbus_probe import ROOT, load_catalog, load_source_extras


def private_path(path: Path) -> Path:
    resolved = path.resolve()
    if not resolved.is_relative_to((ROOT / "diagnostics").resolve()):
        raise ValueError("Input and output must be inside git-ignored diagnostics/")
    return resolved


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--zones", nargs="+", type=int, required=True)
    args = parser.parse_args()
    if not args.zones or not set(args.zones) <= set(range(1, 13)):
        parser.error("--zones must contain values 1-12")
    input_path, output_path = private_path(args.input), private_path(args.output)
    if output_path.exists():
        parser.error("Output already exists; choose a fresh private path")
    snapshot = json.loads(input_path.read_text(encoding="utf-8-sig"))
    if snapshot.get("source") != "ha_entity_registry_and_recorder_readonly":
        parser.error("Not a supported HA snapshot")
    catalog = load_catalog(sorted(set(args.zones)))
    keys = sorted((row["key"] for row in catalog), key=len, reverse=True)
    entity_by_key = {}
    for entity in snapshot["entities"]:
        key = next((name for name in keys if entity["unique_id"].endswith("_" + name)), None)
        if key is not None:
            entity_by_key[key] = entity
    rows = []
    for row in catalog + load_source_extras(sorted(set(args.zones))):
        entity = entity_by_key.get(row["key"])
        if entity is None:
            status = "not_registered" if row["platforms"] else "not_implemented"
        elif entity["disabled_by"]:
            status = "disabled"
        else:
            status = entity["recorder_status"]
        rows.append(
            {
                "register_key": row["key"],
                "address": row["address"],
                "count": row["count"],
                "code_platforms": "+".join(row["platforms"]),
                "ha_status": status,
                "last_recorded_ts": entity["last_updated_ts"] if entity else "",
                "bus_availability": "unverified",
            }
        )
    output_path.parent.mkdir(exist_ok=True)
    with output_path.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    from collections import Counter

    print(f"Compared {len(rows)} register candidates; HA statuses: {dict(Counter(row['ha_status'] for row in rows))}")
    print(f"Saved private comparison to {output_path}")


if __name__ == "__main__":
    main()
