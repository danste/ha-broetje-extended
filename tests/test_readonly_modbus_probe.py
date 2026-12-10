"""Safety boundary and response parsing tests for the standalone probe."""

import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from readonly_modbus_probe import classify_words, load_catalog, load_source_extras, read_registers  # noqa: E402


class FakeSocket:
    def __init__(self, response):
        self.response = response
        self.requests = []

    def sendall(self, request):
        self.requests.append(request)

    def recv(self, count):
        data, self.response = self.response[:count], self.response[count:]
        return data


class ReadonlyProbeTests(unittest.TestCase):
    def test_only_read_functions_and_exact_response(self):
        row = {"type": "holding", "address": 464, "count": 1, "data_type": "uint8"}
        response = struct.pack(">HHHBBBH", 7, 0, 5, 100, 3, 2, 1)
        sock = FakeSocket(response)
        self.assertEqual(read_registers(sock, 7, 100, row), {"status": "available", "raw_words": [1]})
        self.assertEqual(sock.requests[0][7], 3)
        self.assertEqual(struct.unpack(">HH", sock.requests[0][-4:]), (464, 1))
        row["type"] = "input"
        sock = FakeSocket(struct.pack(">HHHBBBH", 8, 0, 5, 100, 4, 2, 0xFFFF))
        self.assertEqual(read_registers(sock, 8, 100, row)["status"], "sentinel")
        self.assertEqual(sock.requests[0][7], 4)
        row["type"] = "coil"
        with self.assertRaises(KeyError):
            read_registers(sock, 9, 100, row)

    def test_modbus_exception_and_catalog_disjoint(self):
        row = {"type": "holding", "address": 971, "count": 3, "data_type": "octets"}
        sock = FakeSocket(struct.pack(">HHHBBB", 1, 0, 3, 100, 0x83, 2))
        self.assertEqual(read_registers(sock, 1, 100, row), {"status": "exception", "exception_code": 2})
        code = load_catalog([1])
        extras = load_source_extras([1])
        self.assertFalse({(r["address"], r["count"]) for r in code} & {(r["address"], r["count"]) for r in extras})
        self.assertIn("zone1_holiday_start", {r["key"] for r in code})

    def test_eight_bit_enum_no_data_is_not_available(self):
        self.assertEqual(classify_words("enum8", [0xFF]), "sentinel")
        self.assertEqual(classify_words("enum8", [1]), "available")
        self.assertEqual(classify_words("uint16", [0xFF]), "available")
        self.assertEqual(classify_words("int8", [0x80]), "sentinel")
        self.assertEqual(classify_words("int16", [0x8000]), "sentinel")
        self.assertEqual(classify_words("int32", [0x8000, 0]), "sentinel")


if __name__ == "__main__":
    unittest.main()
