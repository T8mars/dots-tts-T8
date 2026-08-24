"""Split a large desktop archive into GitHub-compatible verified parts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any


def sha256(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def split_asset(
    source: str | Path,
    output_dir: str | Path,
    *,
    version: str,
    part_size: int = 1800 * 1024 * 1024,
    minimum_free_space: int | None = None,
    source_info: dict[str, str] | None = None,
) -> tuple[list[Path], Path]:
    archive = Path(source).expanduser().resolve()
    root = Path(output_dir).expanduser().resolve()
    if not archive.is_file():
        raise FileNotFoundError(archive)
    if part_size <= 0 or part_size >= 2 * 1024**3:
        raise ValueError("part_size must be positive and smaller than 2 GiB.")
    root.mkdir(parents=True, exist_ok=True)
    archive_size = archive.stat().st_size
    archive_hash = sha256(archive)
    parts: list[Path] = []
    metadata: list[dict[str, Any]] = []
    with archive.open("rb") as input_stream:
        index = 1
        while True:
            first = input_stream.read(min(part_size, 8 * 1024 * 1024))
            if not first:
                break
            part = root / f"{archive.name}.part{index:03d}"
            temporary = part.with_name(f".{part.name}.tmp")
            digest = hashlib.sha256()
            written = 0
            with temporary.open("wb") as output_stream:
                chunk = first
                while chunk:
                    output_stream.write(chunk)
                    digest.update(chunk)
                    written += len(chunk)
                    if written >= part_size:
                        break
                    chunk = input_stream.read(min(8 * 1024 * 1024, part_size - written))
                output_stream.flush()
                os.fsync(output_stream.fileno())
            temporary.replace(part)
            parts.append(part)
            metadata.append(
                {
                    "index": index,
                    "name": part.name,
                    "size": written,
                    "sha256": digest.hexdigest(),
                }
            )
            index += 1
    if not parts:
        raise ValueError("Cannot split an empty archive.")
    manifest = {
        "schema_version": 1,
        "version": version,
        "platform": "win32",
        "arch": "x64",
        "archive": {
            "name": archive.name,
            "size": archive_size,
            "sha256": archive_hash,
        },
        "minimum_free_space": int(
            minimum_free_space
            if minimum_free_space is not None
            else max(archive_size * 3, 12 * 1024**3)
        ),
        "source": source_info or {},
        "parts": metadata,
    }
    manifest_path = root / f"desktop-full-v{version}-parts.json"
    temporary_manifest = manifest_path.with_name(f".{manifest_path.name}.tmp")
    temporary_manifest.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    temporary_manifest.replace(manifest_path)
    return parts, manifest_path


def join_asset(
    manifest_path: str | Path,
    parts_dir: str | Path,
    output_path: str | Path,
) -> Path:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    root = Path(parts_dir).resolve()
    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(f".{output.name}.tmp")
    digest = hashlib.sha256()
    total = 0
    with temporary.open("wb") as destination:
        for expected_index, item in enumerate(manifest["parts"], start=1):
            if int(item["index"]) != expected_index:
                raise ValueError("Release parts are not in contiguous order.")
            name = str(item["name"])
            if Path(name).name != name:
                raise ValueError("Release part name is unsafe.")
            part = root / name
            if not part.is_file() or part.stat().st_size != int(item["size"]):
                raise RuntimeError(f"Release part is missing or has wrong size: {name}")
            if sha256(part) != str(item["sha256"]).lower():
                raise RuntimeError(f"Release part hash mismatch: {name}")
            with part.open("rb") as source:
                for chunk in iter(lambda: source.read(8 * 1024 * 1024), b""):
                    destination.write(chunk)
                    digest.update(chunk)
                    total += len(chunk)
        destination.flush()
        os.fsync(destination.fileno())
    archive = manifest["archive"]
    if (
        total != int(archive["size"])
        or digest.hexdigest() != str(archive["sha256"]).lower()
    ):
        temporary.unlink(missing_ok=True)
        raise RuntimeError("Reassembled archive failed size/SHA-256 verification.")
    temporary.replace(output)
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--part-size-mib", type=int, default=1800)
    args = parser.parse_args()
    parts, manifest = split_asset(
        args.source,
        args.output_dir,
        version=args.version,
        part_size=args.part_size_mib * 1024 * 1024,
    )
    print(
        json.dumps(
            {"manifest": str(manifest), "parts": [str(part) for part in parts]},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
