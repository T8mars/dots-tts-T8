from __future__ import annotations

import json
from pathlib import Path

from dots_tts_t8 import model_download


def test_download_retries_transient_failures(monkeypatch, tmp_path: Path) -> None:
    calls = []
    catalog_path = tmp_path / "catalog.json"
    catalog_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "models": {
                    "mf-2steps": {
                        "display_name": "test",
                        "repo_id": "dots-studio/dots.tts-mf-2steps",
                        "revision": "test-revision",
                        "runtime": "tts",
                        "recommended": True,
                        "description": "test",
                        "sampling": {
                            "locked": True,
                            "ode_method": "euler",
                            "num_steps": 2,
                            "guidance_scale": 0.0,
                        },
                        "files": {
                            "config.json": {
                                "size": 2,
                                "sha256": "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a",
                            }
                        },
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    def fake_snapshot_download(**kwargs):
        calls.append(kwargs)
        if len(calls) < 3:
            raise OSError("temporary TLS failure")
        model_dir = Path(kwargs["local_dir"])
        (model_dir / "config.json").write_text("{}", encoding="utf-8")
        return str(model_dir)

    monkeypatch.setattr(model_download, "_snapshot_download", fake_snapshot_download)
    events = []
    path, report = model_download.download_model(
        "mf-2steps",
        tmp_path,
        catalog_path=catalog_path,
        progress=events.append,
        retry_delay_seconds=0,
    )

    assert path.name == "dots.tts-mf-2steps"
    assert report.valid
    assert report.checked_hashes
    assert len(calls) == 3
    assert [event["event"] for event in events].count("retry") == 2
    assert calls[-1]["endpoint"] is None
