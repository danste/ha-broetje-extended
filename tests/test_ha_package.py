"""Check that the Home Assistant archive is installable and private-data free."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "build_ha_package.py"


class PackageTest(unittest.TestCase):
    def test_archive_contains_only_the_integration(self):
        spec = importlib.util.spec_from_file_location("build_ha_package", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temporary:
            path, digest, count = module.build_package(
                Path(temporary) / "integration.zip"
            )
            self.assertEqual(len(digest), 64)
            with ZipFile(path) as archive:
                names = archive.namelist()
                self.assertEqual(count, len(names))
                self.assertTrue(all(name.startswith(
                    "custom_components/broetje_heating/"
                ) for name in names))
                self.assertFalse(any("diagnostics" in name for name in names))
                manifest = json.loads(archive.read(
                    "custom_components/broetje_heating/manifest.json"
                ))
                self.assertEqual(manifest["domain"], "broetje_heating")
                source_manifest = json.loads(
                    (ROOT / "custom_components/broetje_heating/manifest.json").read_text(
                        encoding="utf-8"
                    )
                )
                self.assertEqual(manifest["version"], source_manifest["version"])
                self.assertIn(
                    "custom_components/broetje_heating/devices/iwr_additional_reads.py",
                    names,
                )
                self.assertIn(
                    "custom_components/broetje_heating/iwr_write_policy.py", names
                )
                self.assertIn(
                    "custom_components/broetje_heating/frontend/broetje-parameter-card.js",
                    names,
                )


if __name__ == "__main__":
    unittest.main()
