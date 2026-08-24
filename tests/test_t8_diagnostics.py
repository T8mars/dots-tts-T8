from __future__ import annotations

import json
import zipfile
from pathlib import Path

from dots_tts_t8.diagnostics import write_diagnostic_bundle


def test_diagnostic_bundle_is_allowlisted_and_redacts_logs(tmp_path: Path) -> None:
    log = tmp_path / "dots.log"
    log.write_text(
        f"home={Path.home()}\nauthorization: top-secret\nnormal line\n",
        encoding="utf-8",
    )
    output, report = write_diagnostic_bundle(
        tmp_path / "support.zip",
        app="test",
        version="1.2.3",
        runtime={"loaded": False},
        log_files=[log],
    )
    assert report["application"]["version"] == "1.2.3"
    with zipfile.ZipFile(output) as archive:
        assert set(archive.namelist()) == {
            "diagnostic-report.json",
            "logs/log-01-dots.log",
        }
        payload = json.loads(archive.read("diagnostic-report.json"))
        assert "environment variables" in payload["privacy"]["excluded"]
        sanitized = archive.read("logs/log-01-dots.log").decode()
        assert "top-secret" not in sanitized
        assert str(Path.home()) not in sanitized
        assert "<REDACTED>" in sanitized


def test_diagnostic_bundle_requires_zip_extension(tmp_path: Path) -> None:
    try:
        write_diagnostic_bundle(tmp_path / "support.txt", app="test", version="1")
    except ValueError as exc:
        assert ".zip" in str(exc)
    else:
        raise AssertionError("non-ZIP output was accepted")
