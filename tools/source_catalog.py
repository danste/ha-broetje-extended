"""Extract documented GTW-08 read targets from the bundled XLSX (stdlib only)."""

import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NS = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def load_xlsx_catalog(zones: list[int]) -> list[dict]:
    result = []
    with zipfile.ZipFile(ROOT / "GTW-08-Modbus-parameterlijst.xlsx") as archive:
        shared = ET.fromstring(archive.read("xl/sharedStrings.xml"))
        strings = ["".join(node.text or "" for node in item.findall(".//x:t", NS)) for item in shared.findall("x:si", NS)]
        for sheet_number in range(2, 14):
            name = f"xl/worksheets/sheet{sheet_number}.xml"
            sheet = ET.fromstring(archive.read(name))
            for row in sheet.findall(".//x:sheetData/x:row", NS):
                cells = {}
                for cell in row.findall("x:c", NS):
                    value = cell.find("x:v", NS)
                    if value is not None:
                        content = value.text or ""
                        cells[re.match(r"[A-Z]+", cell.get("r")).group()] = strings[int(content)] if cell.get("t") == "s" else content
                address = cells.get("A", "")
                size = cells.get("E" if sheet_number == 7 else "D", "")
                dtype = cells.get("F" if sheet_number == 7 else "E", "")
                if not re.fullmatch(r"\d+", address) or not re.fullmatch(r"\d+", size):
                    continue
                count = (int(size) + 1) // 2
                if not 1 <= count <= 125 or dtype.upper() not in {"UINT8", "INT8", "ENUM8", "UINT16", "INT16", "UINT32", "INT32", "OCTET_STRING", "OCTETSTRING", "VISIBLE_STRING", "VISIBLESTRING", "BITFIELD16"}:
                    continue
                offsets = [(zone - 1) * 512 for zone in zones] if sheet_number == 7 else [0]
                description = cells.get("D" if sheet_number == 7 else "C", "").strip()
                access = cells.get("H" if sheet_number == 7 else "G", "").strip()
                version = cells.get("I" if sheet_number == 7 else "H", "").strip()
                for offset in offsets:
                    actual = int(address) + offset
                    result.append({"key": f"xlsx_s{sheet_number}_{actual}", "address": actual, "count": count, "type": "holding", "data_type": dtype.lower(), "scale": 1, "platforms": [], "writable_in_code": False, "source": f"xlsx-sheet{sheet_number}", "description": description, "documented_access": access, "present_from_version": version})
    return result
