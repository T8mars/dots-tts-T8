from __future__ import annotations

import pytest

from dots_tts_t8.runtime_manager import RuntimeSpec


def test_runtime_spec_normalizes_paths(tmp_path) -> None:
    spec = RuntimeSpec(
        "  dots-studio/dots.tts-soar  ",
        cache_dir=str(tmp_path),
        precision=" bfloat16 ",
    ).normalized()

    assert spec.model_name_or_path == "dots-studio/dots.tts-soar"
    assert spec.cache_dir == str(tmp_path.resolve())
    assert spec.precision == "bfloat16"


def test_runtime_spec_rejects_empty_model() -> None:
    with pytest.raises(ValueError, match="cannot be empty"):
        RuntimeSpec("  ").normalized()
