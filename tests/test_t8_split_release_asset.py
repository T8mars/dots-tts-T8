from __future__ import annotations

import json
from pathlib import Path

import pytest
from tools.split_release_asset import join_asset, sha256, split_asset


def test_split_and_join_release_asset(tmp_path: Path) -> None:
    source = tmp_path / "desktop.7z"
    source.write_bytes(bytes(range(256)) * 50)
    parts, manifest = split_asset(
        source, tmp_path / "parts", version="9.9.9", part_size=1024
    )

    assert len(parts) > 1
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    assert payload["version"] == "9.9.9"
    assert [item["index"] for item in payload["parts"]] == list(
        range(1, len(parts) + 1)
    )
    output = join_asset(manifest, parts[0].parent, tmp_path / "joined.7z")
    assert sha256(output) == sha256(source)


def test_join_rejects_corrupt_part(tmp_path: Path) -> None:
    source = tmp_path / "desktop.rar"
    source.write_bytes(b"verified payload" * 100)
    parts, manifest = split_asset(
        source, tmp_path / "parts", version="1.0.0", part_size=128
    )
    parts[0].write_bytes(b"corrupt")
    with pytest.raises(RuntimeError, match="wrong size|hash mismatch"):
        join_asset(manifest, parts[0].parent, tmp_path / "joined.rar")
