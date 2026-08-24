"""Safely apply a verified desktop delta after the Electron process exits."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

WINDOWS_DEVICE_NAMES = {
    "aux",
    "con",
    "nul",
    "prn",
    *(f"com{index}" for index in range(1, 10)),
    *(f"lpt{index}" for index in range(1, 10)),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_relative_path(value: str) -> Path:
    if "\\" in value:
        raise ValueError(f"Update path must use forward slashes: {value}")
    relative = PurePosixPath(value)
    if (
        relative.is_absolute()
        or not relative.parts
        or any(part in {"", ".", ".."} for part in relative.parts)
    ):
        raise ValueError(f"Unsafe update path: {value}")
    for part in relative.parts:
        device_stem = part.rstrip(" .").split(".", 1)[0].casefold()
        if (
            ":" in part
            or part.endswith((" ", "."))
            or device_stem in WINDOWS_DEVICE_NAMES
        ):
            raise ValueError(f"Unsafe Windows update path: {value}")
    return Path(*relative.parts)


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def load_manifest(archive: Path) -> tuple[dict[str, Any], dict[str, zipfile.ZipInfo]]:
    with zipfile.ZipFile(archive) as bundle:
        filenames = [info.filename for info in bundle.infolist() if not info.is_dir()]
        if len(filenames) != len(set(filenames)):
            raise ValueError("Update archive contains duplicate entries.")
        try:
            manifest = json.loads(bundle.read("update-manifest.json"))
        except KeyError as exc:
            raise ValueError("Update archive has no update-manifest.json.") from exc
        if int(manifest.get("schema_version", 0)) != 1:
            raise ValueError("Unsupported internal update schema.")
        infos = {
            info.filename: info
            for info in bundle.infolist()
            if not info.is_dir() and info.filename != "update-manifest.json"
        }
        for info in infos.values():
            if stat.S_ISLNK(info.external_attr >> 16):
                raise ValueError(
                    f"Update archive contains a symbolic link: {info.filename}"
                )
        raw_files = manifest.get("files", [])
        raw_delete = manifest.get("delete", [])
        if not isinstance(raw_files, list) or not isinstance(raw_delete, list):
            raise ValueError("Update manifest files/delete must be arrays.")
        file_paths = [
            str(item.get("path", "")) for item in raw_files if isinstance(item, dict)
        ]
        delete_paths = [str(value) for value in raw_delete]
        if len(file_paths) != len(raw_files):
            raise ValueError("Update manifest contains an invalid file record.")
        if len(file_paths) != len(set(file_paths)) or len(delete_paths) != len(
            set(delete_paths)
        ):
            raise ValueError("Update manifest contains duplicate paths.")
        if set(file_paths) & set(delete_paths):
            raise ValueError("Update manifest cannot replace and delete the same path.")
        expected = {f"payload/{item['path']}": item for item in raw_files}
        if set(infos) != set(expected):
            raise ValueError(
                "Update archive entries do not match its internal manifest."
            )
        for name, item in expected.items():
            safe_relative_path(str(item["path"]))
            if infos[name].file_size != int(item["size"]):
                raise ValueError(f"Update entry size mismatch: {name}")
            digest = str(item.get("sha256", ""))
            if len(digest) != 64 or any(
                character not in "0123456789abcdefABCDEF" for character in digest
            ):
                raise ValueError(f"Update entry has no SHA-256: {name}")
        for value in raw_delete:
            safe_relative_path(str(value))
        return manifest, infos


def wait_for_process(process_id: int, timeout_seconds: int = 300) -> None:
    if process_id <= 0 or os.name != "nt":
        return
    synchronize = 0x00100000
    handle = ctypes.windll.kernel32.OpenProcess(synchronize, False, process_id)
    if not handle:
        return
    try:
        result = ctypes.windll.kernel32.WaitForSingleObject(
            handle, int(timeout_seconds * 1000)
        )
        if result == 0x00000102:
            raise TimeoutError("Timed out waiting for the desktop app to exit.")
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def extract_verified(
    archive: Path, manifest: dict[str, Any], destination: Path
) -> None:
    with zipfile.ZipFile(archive) as bundle:
        for item in manifest["files"]:
            relative = safe_relative_path(str(item["path"]))
            target = (destination / relative).resolve()
            if not _within(target, destination):
                raise ValueError(f"Refusing to extract outside staging: {relative}")
            target.parent.mkdir(parents=True, exist_ok=True)
            with (
                bundle.open(f"payload/{item['path']}") as source,
                target.open("wb") as output,
            ):
                shutil.copyfileobj(source, output, length=1024 * 1024)
            if (
                target.stat().st_size != int(item["size"])
                or sha256(target) != item["sha256"]
            ):
                raise ValueError(f"Extracted update failed verification: {relative}")


def apply_payload(
    app_root: Path,
    staging: Path,
    manifest: dict[str, Any],
    *,
    current_version: str,
) -> Path:
    root = app_root.resolve()
    if root.parent == root or not (root / "resources" / "app.asar").is_file():
        raise ValueError(f"Invalid desktop application root: {root}")
    supported = [str(item) for item in manifest.get("from_versions", [])]
    if supported and current_version not in supported:
        raise ValueError(
            f"Update {manifest.get('version')} cannot replace version {current_version}."
        )
    backup = (
        root
        / ".t8-update-backups"
        / (f"v{current_version}-{time.strftime('%Y%m%d-%H%M%S')}")
    )
    changed: list[tuple[Path, bool]] = []
    try:
        for item in manifest["files"]:
            relative = safe_relative_path(str(item["path"]))
            source = (staging / relative).resolve()
            target = (root / relative).resolve()
            if not _within(source, staging) or not _within(target, root):
                raise ValueError(f"Unsafe update target: {relative}")
            existed = target.is_file()
            if existed:
                saved = backup / relative
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, saved)
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(f".{target.name}.t8-new")
            shutil.copy2(source, temporary)
            os.replace(temporary, target)
            changed.append((relative, existed))
        for raw in manifest.get("delete", []):
            relative = safe_relative_path(str(raw))
            target = (root / relative).resolve()
            if not _within(target, root):
                raise ValueError(f"Unsafe delete target: {relative}")
            if target.is_file():
                saved = backup / relative
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(target, saved)
                changed.append((relative, True))
    except Exception:
        for relative, existed in reversed(changed):
            target = root / relative
            saved = backup / relative
            if existed and saved.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(saved, target)
            elif not existed:
                target.unlink(missing_ok=True)
        raise
    return backup


def prune_update_backups(app_root: Path, *, keep: int = 2) -> list[Path]:
    if keep < 1:
        raise ValueError("At least one update backup must be retained.")
    root = app_root.resolve()
    backup_root = (root / ".t8-update-backups").resolve()
    if not _within(backup_root, root) or not backup_root.is_dir():
        return []
    directories = sorted(
        (item for item in backup_root.iterdir() if item.is_dir()),
        key=lambda item: item.stat().st_mtime_ns,
        reverse=True,
    )
    removed: list[Path] = []
    for directory in directories[keep:]:
        resolved = directory.resolve()
        if not _within(resolved, backup_root) or resolved.parent != backup_root:
            raise ValueError(f"Unsafe update backup path: {resolved}")
        shutil.rmtree(resolved)
        removed.append(resolved)
    return removed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--app-root", required=True)
    parser.add_argument("--current-version", required=True)
    parser.add_argument("--wait-pid", type=int, default=0)
    parser.add_argument("--relaunch", default="")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    archive = Path(args.archive).expanduser().resolve()
    app_root = Path(args.app_root).expanduser().resolve()
    expected = args.expected_sha256.strip().lower()
    result_path = archive.with_suffix(".result.json")
    result: dict[str, Any]
    try:
        if not archive.is_file() or sha256(archive) != expected:
            raise ValueError("Outer update archive SHA-256 mismatch.")
        manifest, _infos = load_manifest(archive)
        wait_for_process(int(args.wait_pid))
        with tempfile.TemporaryDirectory(prefix="dots-tts-update-") as temporary:
            staging = Path(temporary).resolve()
            extract_verified(archive, manifest, staging)
            backup = apply_payload(
                app_root,
                staging,
                manifest,
                current_version=args.current_version,
            )
            prune_update_backups(app_root, keep=2)
        result = {
            "ok": True,
            "version": manifest["version"],
            "backup": str(backup),
        }
        if args.relaunch:
            executable = Path(args.relaunch).expanduser().resolve()
            if _within(executable, app_root) and executable.is_file():
                subprocess.Popen(
                    [str(executable)],
                    cwd=app_root,
                    creationflags=(
                        getattr(subprocess, "DETACHED_PROCESS", 0)
                        | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                    ),
                    close_fds=True,
                )
    except Exception as exc:
        result = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        result_path.write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        raise
    result_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
