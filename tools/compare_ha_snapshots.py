"""Compare two private, read-only Home Assistant entity/recorder snapshots.

Both inputs and the output must remain in git-ignored diagnostics/. Recorder
states are historical and are not compared as live Modbus measurements.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRIVATE = (ROOT / "diagnostics").resolve()
FIELDS = (
    "unique_id", "before_entity_id", "after_entity_id", "change",
    "before_disabled", "after_disabled", "before_recorder_status",
    "after_recorder_status",
)


def private_path(path: Path) -> Path:
    resolved = path.resolve()
    if not resolved.is_relative_to(PRIVATE):
        raise ValueError("Paths must stay inside git-ignored diagnostics/")
    return resolved


def load_snapshot(path: Path) -> dict[str, dict]:
    data = json.loads(private_path(path).read_text(encoding="utf-8-sig"))
    if data.get("source") != "ha_entity_registry_and_recorder_readonly":
        raise ValueError("Unsupported snapshot source")
    return {
        item["unique_id"]: item for item in data["entities"]
        if item.get("unique_id")
    }


def compare(before: dict[str, dict], after: dict[str, dict]) -> list[dict[str, str]]:
    rows = []
    for unique_id in sorted(before.keys() | after.keys()):
        old, new = before.get(unique_id), after.get(unique_id)
        rows.append({
            "unique_id": unique_id,
            "before_entity_id": old.get("entity_id", "") if old else "",
            "after_entity_id": new.get("entity_id", "") if new else "",
            "change": "new" if old is None else "removed" if new is None else "existing",
            "before_disabled": str(old.get("disabled_by") or "") if old else "",
            "after_disabled": str(new.get("disabled_by") or "") if new else "",
            "before_recorder_status": old.get("recorder_status", "") if old else "",
            "after_recorder_status": new.get("recorder_status", "") if new else "",
        })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = private_path(args.output)
    if output.exists():
        parser.error("Output already exists; choose a fresh private path")
    rows = compare(load_snapshot(args.before), load_snapshot(args.after))
    output.parent.mkdir(exist_ok=True)
    with output.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Compared {len(rows)} entities: {dict(Counter(row['change'] for row in rows))}")
    print("Recorder status is historical, not a live bus comparison.")


if __name__ == "__main__":
    main()
