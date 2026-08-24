from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from dots_tts_t8.asr_sidecar import _validate_endpoint, read_discovery


def test_sidecar_discovery_accepts_only_authenticated_loopback(tmp_path: Path) -> None:
    discovery = tmp_path / "asr.json"
    discovery.write_text(
        json.dumps(
            {
                "api_version": 1,
                "endpoint": "http://127.0.0.1:8765",
                "token": "x" * 32,
                "expires_at": time.time() + 60,
            }
        ),
        encoding="utf-8",
    )
    assert read_discovery(discovery)["endpoint"].endswith(":8765")
    with pytest.raises(ValueError, match="loopback"):
        _validate_endpoint("https://example.com")
    with pytest.raises(ValueError, match="unsupported"):
        _validate_endpoint("http://127.0.0.1:8765?token=leak")


def test_sidecar_discovery_rejects_expired_or_short_token(tmp_path: Path) -> None:
    discovery = tmp_path / "asr.json"
    discovery.write_text(
        json.dumps(
            {
                "api_version": 1,
                "endpoint": "http://localhost:8765",
                "token": "short",
                "expires_at": time.time() - 1,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="expired"):
        read_discovery(discovery)
