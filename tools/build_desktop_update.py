"""Build a file-level, rollback-capable desktop update ZIP."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import zipfile
from pathlib import Path

EXCLUDED_PARTS = {
    ".t8-update-backups",
}

ZIP_EPOCH = (1980, 1, 1, 0, 0, 0)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inventory(root: Path) -> dict[str, dict[str, object]]:
    result: dict[str, dict[str, object]] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if any(part in EXCLUDED_PARTS for part in relative.parts):
            continue
        result[relative.as_posix()] = {
            "path": path,
            "size": path.stat().st_size,
            "sha256": sha256(path),
        }
    return result


def _write_deterministic_bytes(
    bundle: zipfile.ZipFile, archive_name: str, payload: bytes
) -> None:
    info = zipfile.ZipInfo(archive_name, ZIP_EPOCH)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    bundle.writestr(info, payload)


def _write_deterministic_file(
    bundle: zipfile.ZipFile, source: Path, archive_name: str
) -> None:
    info = zipfile.ZipInfo(archive_name, ZIP_EPOCH)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    with source.open("rb") as input_stream, bundle.open(info, "w") as output_stream:
        shutil.copyfileobj(input_stream, output_stream, length=1024 * 1024)


def build_update(
    previous_root: Path,
    current_root: Path,
    output_dir: Path,
    *,
    version: str,
    from_version: str,
    notes: str = "",
) -> tuple[Path, Path]:
    previous = inventory(previous_root.resolve())
    current = inventory(current_root.resolve())
    changed = [
        name
        for name, metadata in current.items()
        if name not in previous
        or metadata["size"] != previous[name]["size"]
        or metadata["sha256"] != previous[name]["sha256"]
    ]
    deleted = sorted(set(previous) - set(current))
    files = [
        {
            "path": name,
            "size": current[name]["size"],
            "sha256": current[name]["sha256"],
        }
        for name in changed
    ]
    internal = {
        "schema_version": 1,
        "version": version,
        "from_versions": [from_version],
        "files": files,
        "delete": deleted,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    archive = output_dir / f"desktop-update-v{version}-from-v{from_version}.zip"
    temporary = archive.with_name(f".{archive.name}.tmp")
    with zipfile.ZipFile(
        temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as bundle:
        _write_deterministic_bytes(
            bundle,
            "update-manifest.json",
            json.dumps(internal, ensure_ascii=False, indent=2).encode("utf-8"),
        )
        for item in files:
            _write_deterministic_file(
                bundle,
                current[item["path"]]["path"],
                f"payload/{item['path']}",
            )
    os.replace(temporary, archive)
    external = {
        "schema_version": 1,
        "channel": "stable",
        "version": version,
        "platform": "win32",
        "arch": "x64",
        "from_versions": [from_version],
        "asset_name": archive.name,
        "asset_size": archive.stat().st_size,
        "asset_sha256": sha256(archive),
        "notes": notes,
    }
    manifest = output_dir / "desktop-update.json"
    manifest.write_text(
        json.dumps(external, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return archive, manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--previous-root", required=True)
    parser.add_argument("--current-root", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--from-version", required=True)
    parser.add_argument("--notes", default="")
    args = parser.parse_args()
    archive, manifest = build_update(
        Path(args.previous_root),
        Path(args.current_root),
        Path(args.output_dir),
        version=args.version,
        from_version=args.from_version,
        notes=args.notes,
    )
    print(json.dumps({"archive": str(archive), "manifest": str(manifest)}))


if __name__ == "__main__":
    main()
