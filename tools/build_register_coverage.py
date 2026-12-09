"""Generate a source-level IWR coverage matrix; never connects to Modbus."""

import csv
from pathlib import Path

from readonly_modbus_probe import ROOT, load_catalog, load_source_extras


def main() -> None:
    source = ROOT / "custom_components/broetje_heating/register_map.csv"
    target = ROOT / "docs/register_coverage.csv"
    with source.open(encoding="utf-8", newline="") as handle:
        documented = {row["ha_sensor_name"]: row for row in csv.DictReader(handle)}
    rows = []
    for item in load_catalog(list(range(1, 13))):
        spec = documented.get(item["key"], {})
        if spec and (int(spec["register"]) != item["address"] or int(spec["size"]) != item["count"]):
            raise ValueError(f"Catalog address/count mismatch: {item['key']}")
        rows.append(
            {
                "register_key": item["key"],
                "address": item["address"],
                "count": item["count"],
                "type": item["type"],
                "category": spec.get("category", "code-only"),
                "description": spec.get("description_en", "") or item.get("description", ""),
                "documented_access": spec.get("rw_spec", "not in CSV"),
                "csv_implemented_access": spec.get("rw_implemented", "not in CSV"),
                "platforms": "+".join(item["platforms"]) or "none",
                "writable_in_code": "yes" if item["writable_in_code"] else "no",
                "device_availability": "unverified",
            }
        )
    if set(documented) - {item["register_key"] for item in rows}:
        raise ValueError("CSV contains registers absent from code catalog")
    target.parent.mkdir(exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} catalog rows to {target}")
    print(f"CSV entries: {len(documented)}; code-only: {sum(row['category'] == 'code-only' for row in rows)}")
    print(f"No entity: {sum(row['platforms'] == 'none' for row in rows)}")
    print(f"Documented R/W, not implemented in CSV: {sum(row['documented_access'] == 'R/W' and row['csv_implemented_access'] != 'R/W' for row in rows)}")
    extra_target = ROOT / "docs/source_register_gaps.csv"
    extras = load_source_extras(list(range(1, 13)))
    with extra_target.open("w", encoding="utf-8", newline="") as handle:
        fieldnames = ("register_key", "address", "count", "source", "description", "documented_access", "present_from_version", "device_availability")
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for item in extras:
            writer.writerow({"register_key": item["key"], "address": item["address"], "count": item["count"], "source": item["source"], "description": item.get("description", ""), "documented_access": item.get("documented_access", "check source"), "present_from_version": item.get("present_from_version", ""), "device_availability": "unverified"})
    print(f"XLSX-only/source-extra candidates: {len(extras)} -> {extra_target}")


if __name__ == "__main__":
    main()
