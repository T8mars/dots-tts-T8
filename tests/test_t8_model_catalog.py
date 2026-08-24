from __future__ import annotations

import json
from pathlib import Path

import pytest

from dots_tts_t8.model_catalog import ModelCatalog


def test_default_catalog_pins_recommended_models() -> None:
    catalog = ModelCatalog.load()

    assert catalog.keys() == ("soar", "mf-2steps", "edit")
    assert catalog.get("soar").revision == "2f9b3e18d70d670d4c701da2dc55ded5755815ce"
    assert catalog.get("mf-2steps").sampling.locked is True
    assert catalog.get("mf-2steps").sampling.num_steps == 2
    assert catalog.get("edit").runtime == "edit"
    assert catalog.get("edit").revision == "e2aea9cab95a802a63f1a491702a1cc8bf796b30"
    for artifact in catalog.values():
        critical = {
            item.relative_path: item.sha256
            for item in artifact.files
            if item.relative_path
            in {
                "model.safetensors",
                "speaker_encoder.safetensors",
                "vocoder.safetensors",
            }
        }
        assert all(value and len(value) == 64 for value in critical.values())


def test_validate_directory_reports_missing_files(tmp_path: Path) -> None:
    report = ModelCatalog.load().validate_directory("soar", tmp_path)

    assert not report.valid
    assert any(issue.relative_path == "model.safetensors" for issue in report.issues)


def test_validate_directory_accepts_exact_fixture(tmp_path: Path) -> None:
    manifest_path = tmp_path / "catalog.json"
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    (model_dir / "config.json").write_bytes(b"{}")
    manifest_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "models": {
                    "fixture": {
                        "display_name": "Fixture",
                        "repo_id": "local/fixture",
                        "revision": "abc",
                        "runtime": "tts",
                        "sampling": {
                            "locked": False,
                            "ode_method": "euler",
                            "num_steps": 10,
                            "guidance_scale": 1.2,
                        },
                        "files": {"config.json": {"size": 2}},
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    report = ModelCatalog.load(manifest_path).validate_directory("fixture", model_dir)

    assert report.valid
    assert report.as_dict()["issues"] == []


def test_unknown_model_is_explicit() -> None:
    with pytest.raises(KeyError, match="Unknown dots.tts model"):
        ModelCatalog.load().get("unknown")
