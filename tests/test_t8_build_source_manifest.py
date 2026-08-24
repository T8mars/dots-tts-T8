from __future__ import annotations

import json
from pathlib import Path

from tools.build_source_manifest import build_manifests


def test_build_manifest_records_hashes_without_self_reference(tmp_path: Path) -> None:
    project = tmp_path / "project"
    portable = project / "portable"
    (project / "desktop").mkdir(parents=True)
    portable.mkdir()
    (project / "desktop" / "package-lock.json").write_text("{}", encoding="utf-8")
    (project / "T8_UPSTREAM_BASELINE.json").write_text(
        json.dumps({"tag": "v0.3.1", "commit": "abc"}), encoding="utf-8"
    )
    (portable / "app.exe").write_bytes(b"app")
    buildinfo, manifest = build_manifests(
        project, portable, version="1.0.0", archiver="7-Zip test"
    )
    files = json.loads(manifest.read_text(encoding="utf-8"))["files"]
    assert files == [
        {
            "path": "app.exe",
            "size": 3,
            "sha256": "a172cedcae47474b615c54d510a5d84a8dea3032e958587430b413538be3f333",
        }
    ]
    info = json.loads(buildinfo.read_text(encoding="utf-8"))
    assert info["source"]["upstream_commit"] == "abc"
    assert info["build"]["file_count"] == 1
