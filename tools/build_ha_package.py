"""Build a local Home Assistant install archive from the integration source.

Only files inside custom_components/broetje_heating are packaged. Private
diagnostics, development tools and local connection details are excluded.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "broetje_heating"
ALLOWED_SUFFIXES = {".py", ".json", ".yaml", ".csv", ".png", ".js"}


def build_package(output: Path | None = None) -> tuple[Path, str, int]:
    """Validate and zip the integration into a directly extractable archive."""
    manifest = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))
    if manifest["domain"] != COMPONENT.name or not manifest.get("version"):
        raise ValueError("Manifest domain or version does not match package")

    files = sorted(
        path for path in COMPONENT.rglob("*")
        if path.is_file() and path.suffix in ALLOWED_SUFFIXES
        and "__pycache__" not in path.parts
    )
    if not files or not (COMPONENT / "__init__.py") in files:
        raise ValueError("Integration source is incomplete")
    for path in files:
        content = path.read_bytes()
        if path.suffix == ".py":
            compile(content, str(path), "exec")
        elif path.suffix == ".json":
            json.loads(content)

    if output is None:
        output = ROOT / "dist" / f"broetje-heating-{manifest['version']}.zip"
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    return output, digest, len(files)


if __name__ == "__main__":
    package, sha256, count = build_package()
    print(f"Package: {package}")
    print(f"Files: {count}")
    print(f"SHA-256: {sha256}")
