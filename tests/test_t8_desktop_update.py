from __future__ import annotations

import importlib.util
import json
import zipfile
from pathlib import Path


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


ROOT = Path(__file__).resolve().parents[1]
APPLIER = _load("t8_apply_update_test", ROOT / "scripts" / "t8_apply_update.py")
BUILDER = _load("t8_build_update_test", ROOT / "tools" / "build_desktop_update.py")
apply_payload = APPLIER.apply_payload
prune_update_backups = APPLIER.prune_update_backups
extract_verified = APPLIER.extract_verified
load_manifest = APPLIER.load_manifest
safe_relative_path = APPLIER.safe_relative_path
sha256 = APPLIER.sha256
build_update = BUILDER.build_update


def _write_app(root: Path, *, app: str, stale: str | None, extra: str | None) -> None:
    (root / "resources").mkdir(parents=True)
    (root / "resources" / "app.asar").write_text(app, encoding="utf-8")
    if stale is not None:
        (root / "stale.txt").write_text(stale, encoding="utf-8")
    if extra is not None:
        (root / "extra.txt").write_text(extra, encoding="utf-8")


def test_desktop_delta_build_verify_apply_and_rollback_backup(tmp_path: Path) -> None:
    previous = tmp_path / "previous"
    current = tmp_path / "current"
    target = tmp_path / "target"
    _write_app(previous, app="v0.4", stale="remove", extra=None)
    _write_app(current, app="v0.5", stale=None, extra="new")
    _write_app(target, app="v0.4", stale="remove", extra=None)

    archive, external_path = build_update(
        previous,
        current,
        tmp_path / "release",
        version="0.5.0",
        from_version="0.4.0",
        notes="test",
    )
    external = json.loads(external_path.read_text(encoding="utf-8"))
    assert external["asset_sha256"] == sha256(archive)
    assert external["asset_size"] == archive.stat().st_size

    manifest, infos = load_manifest(archive)
    assert set(infos) == {
        "payload/resources/app.asar",
        "payload/extra.txt",
    }
    staging = tmp_path / "staging"
    staging.mkdir()
    extract_verified(archive, manifest, staging)
    backup = apply_payload(target, staging, manifest, current_version="0.4.0")
    assert (target / "resources" / "app.asar").read_text() == "v0.5"
    assert (target / "extra.txt").read_text() == "new"
    assert not (target / "stale.txt").exists()
    assert (backup / "resources" / "app.asar").read_text() == "v0.4"
    assert (backup / "stale.txt").read_text() == "remove"


def test_desktop_delta_is_deterministic_and_includes_comfyui_node(
    tmp_path: Path,
) -> None:
    previous = tmp_path / "previous"
    current = tmp_path / "current"
    _write_app(previous, app="same", stale=None, extra=None)
    _write_app(current, app="same", stale=None, extra=None)
    previous_node = previous / "ComfyUI-Node" / "comfyui-dots-tts-T8"
    current_node = current / "ComfyUI-Node" / "comfyui-dots-tts-T8"
    previous_node.mkdir(parents=True)
    current_node.mkdir(parents=True)
    (previous_node / "nodes_v3.py").write_text("old", encoding="utf-8")
    (current_node / "nodes_v3.py").write_text("new", encoding="utf-8")

    first, _ = build_update(
        previous,
        current,
        tmp_path / "release-a",
        version="0.6.1",
        from_version="0.6.0",
    )
    second, _ = build_update(
        previous,
        current,
        tmp_path / "release-b",
        version="0.6.1",
        from_version="0.6.0",
    )

    assert first.read_bytes() == second.read_bytes()
    manifest, infos = load_manifest(first)
    node_path = "ComfyUI-Node/comfyui-dots-tts-T8/nodes_v3.py"
    assert node_path in {item["path"] for item in manifest["files"]}
    assert f"payload/{node_path}" in infos


def test_update_archive_rejects_unmanifested_entry(tmp_path: Path) -> None:
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr(
            "update-manifest.json",
            json.dumps(
                {
                    "schema_version": 1,
                    "version": "0.5.0",
                    "from_versions": ["0.4.0"],
                    "files": [],
                    "delete": [],
                }
            ),
        )
        bundle.writestr("payload/../escape.txt", "bad")
    try:
        load_manifest(archive)
    except ValueError as exc:
        assert "entries do not match" in str(exc)
    else:
        raise AssertionError("unsafe archive was accepted")


def test_update_paths_reject_windows_devices_ads_and_traversal() -> None:
    for value in (
        "../escape.txt",
        "resources/app.asar:stream",
        "CON",
        "payload/NUL.txt",
        "resources/trailing. ",
        "resources\\app.asar",
    ):
        try:
            safe_relative_path(value)
        except ValueError:
            pass
        else:
            raise AssertionError(f"unsafe update path was accepted: {value}")


def test_update_archive_rejects_duplicate_manifest_paths(tmp_path: Path) -> None:
    archive = tmp_path / "duplicate.zip"
    digest = "0" * 64
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr(
            "update-manifest.json",
            json.dumps(
                {
                    "schema_version": 1,
                    "version": "0.5.0",
                    "from_versions": ["0.4.0"],
                    "files": [
                        {"path": "same.txt", "size": 0, "sha256": digest},
                        {"path": "same.txt", "size": 0, "sha256": digest},
                    ],
                    "delete": [],
                }
            ),
        )
        bundle.writestr("payload/same.txt", "")
    try:
        load_manifest(archive)
    except ValueError as exc:
        assert "duplicate paths" in str(exc)
    else:
        raise AssertionError("duplicate manifest path was accepted")


def test_update_backup_retention_keeps_two_newest(tmp_path: Path) -> None:
    app = tmp_path / "app"
    backups = app / ".t8-update-backups"
    backups.mkdir(parents=True)
    for index in range(4):
        path = backups / f"v{index}"
        path.mkdir()
    removed = prune_update_backups(app, keep=2)
    assert len(removed) == 2
    assert len(list(backups.iterdir())) == 2
