"""Create build provenance and a deterministic portable file manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_value(root: Path, *args: str) -> str | None:
    try:
        return subprocess.check_output(
            ["git", "-C", str(root), *args],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def build_timestamp(project_root: Path) -> str:
    raw_epoch = os.environ.get("SOURCE_DATE_EPOCH") or git_value(
        project_root, "log", "-1", "--format=%ct"
    )
    try:
        epoch = int(raw_epoch) if raw_epoch is not None else 0
    except ValueError as exc:
        raise ValueError("SOURCE_DATE_EPOCH must be an integer Unix timestamp.") from exc
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat()


def build_manifests(
    project_root: Path, portable_root: Path, *, version: str, archiver: str
) -> tuple[Path, Path]:
    baseline = json.loads(
        (project_root / "T8_UPSTREAM_BASELINE.json").read_text(encoding="utf-8")
    )
    files = []
    excluded = {"BUILDINFO.json", "FILEMANIFEST.json"}
    for path in sorted(
        (item for item in portable_root.rglob("*") if item.is_file()),
        key=lambda item: item.relative_to(portable_root).as_posix().lower(),
    ):
        relative = path.relative_to(portable_root).as_posix()
        if relative in excluded:
            continue
        files.append(
            {"path": relative, "size": path.stat().st_size, "sha256": sha256(path)}
        )
    file_manifest = portable_root / "FILEMANIFEST.json"
    file_manifest.write_text(
        json.dumps(
            {"schema_version": 1, "version": version, "files": files},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    package_lock = project_root / "desktop" / "package-lock.json"
    buildinfo = {
        "schema_version": 1,
        "version": version,
        "created_at": build_timestamp(project_root),
        "platform": "win32",
        "arch": "x64",
        "source": {
            "integration_commit": git_value(project_root, "rev-parse", "HEAD"),
            "node_commit": git_value(
                project_root / "comfyui-dots-tts-T8", "rev-parse", "HEAD"
            ),
            "upstream_tag": baseline["tag"],
            "upstream_commit": baseline["commit"],
        },
        "build": {
            "python": platform.python_version(),
            "archiver": archiver,
            "package_lock_sha256": sha256(package_lock),
            "file_count": len(files),
            "file_manifest_sha256": sha256(file_manifest),
        },
    }
    buildinfo_path = portable_root / "BUILDINFO.json"
    buildinfo_path.write_text(
        json.dumps(buildinfo, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return buildinfo_path, file_manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--portable-root", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--archiver", required=True)
    args = parser.parse_args()
    outputs = build_manifests(
        args.project_root.resolve(),
        args.portable_root.resolve(),
        version=args.version,
        archiver=args.archiver,
    )
    print(json.dumps({"outputs": [str(path) for path in outputs]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
