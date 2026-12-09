"""Read the bundled GTW-08 XLSX with the Python standard library."""

import argparse
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NS = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--match", default="holiday|hybrid|bival|cost|price|time program|curve")
    parser.add_argument("--sheet", type=int)
    parser.add_argument("--start-row", type=int, default=1)
    parser.add_argument("--end-row", type=int, default=100000)
    args = parser.parse_args()
    with zipfile.ZipFile(ROOT / "GTW-08-Modbus-parameterlijst.xlsx") as archive:
        strings = []
        shared = ET.fromstring(archive.read("xl/sharedStrings.xml"))
        for item in shared.findall("x:si", NS):
            strings.append("".join(node.text or "" for node in item.findall(".//x:t", NS)))
        for name in sorted(n for n in archive.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)):
            if args.sheet is not None and name != f"xl/worksheets/sheet{args.sheet}.xml":
                continue
            sheet = ET.fromstring(archive.read(name))
            print(f"\n{name}")
            for row in sheet.findall(".//x:sheetData/x:row", NS):
                if not args.start_row <= int(row.get("r")) <= args.end_row:
                    continue
                values = []
                for cell in row.findall("x:c", NS):
                    value = cell.find("x:v", NS)
                    if value is None:
                        continue
                    content = value.text or ""
                    if cell.get("t") == "s":
                        content = strings[int(content)]
                    values.append(f"{cell.get('r')}={content.replace(chr(10), ' ')[:120]}")
                if re.search(args.match, " ".join(values), re.IGNORECASE):
                    print(" | ".join(values)[:600])


if __name__ == "__main__":
    main()
