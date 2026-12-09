"""Classify a private read-only Modbus capture without publishing raw values."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from readonly_modbus_probe import ROOT, classify_words


def private_path(path: Path) -> Path:
    result = path.resolve()
    if not result.is_relative_to((ROOT / "diagnostics").resolve()):
        raise ValueError("Paths must stay inside git-ignored diagnostics/")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--additional-input", type=Path, nargs="*", default=[])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ha-comparison", type=Path)
    args = parser.parse_args()
    source, target = private_path(args.input), private_path(args.output)
    if target.exists():
        parser.error("Output already exists")
    captures = [json.loads(source.read_text(encoding="utf-8-sig"))]
    captures.extend(json.loads(private_path(path).read_text(encoding="utf-8-sig")) for path in args.additional_input)
    source_metadata = {}
    for path in (ROOT / "docs/register_coverage.csv", ROOT / "docs/source_register_gaps.csv"):
        with path.open(encoding="utf-8", newline="") as handle:
            source_metadata.update({row["register_key"]: row for row in csv.DictReader(handle)})
    ha = {}
    if args.ha_comparison:
        with private_path(args.ha_comparison).open(encoding="utf-8-sig", newline="") as handle:
            ha = {row["register_key"]: row["ha_status"] for row in csv.DictReader(handle)}
    rows = []
    seen = set()
    for item in (item for capture in captures for item in capture["results"]):
        identity = item["key"]
        if identity in seen:
            parser.error(f"Duplicate register key: {identity}")
        seen.add(identity)
        metadata = source_metadata.get(item["key"], {})
        status = item["status"]
        words = item.get("raw_words", [])
        if status in ("available", "sentinel"):
            status = classify_words(item["data_type"], words)
            if status == "available" and item["data_type"] in ("octets", "octet_string", "octetstring", "visible_string", "visiblestring"):
                if all(word == 0 for word in words):
                    status = "readable_zeroed_block"
                elif len(words) == 10 and words[:9] == [0xFFFF] * 9 and words[9] == 0xFF00:
                    status = "readable_empty_pattern"
                else:
                    status = "readable_opaque_block"
        rows.append(
            {
                "register_key": item["key"],
                "address": item["address"],
                "count": item["count"],
                "source": item.get("source", "integration_code"),
                "description": metadata.get("description", ""),
                "documented_access": metadata.get("documented_access", ""),
                "code_platforms": metadata.get("platforms", "none"),
                "bus_status": status,
                "modbus_exception_code": item.get("exception_code", ""),
                "ha_status": ha.get(item["key"], "not_in_snapshot"),
                "review_note": "read response is not proof of safe write access",
            }
        )
    target.parent.mkdir(exist_ok=True)
    with target.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Analyzed {len(rows)} responses: {dict(Counter(row['bus_status'] for row in rows))}")
    print(f"Saved private status matrix to {target}")


if __name__ == "__main__":
    main()
