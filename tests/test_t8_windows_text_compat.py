from __future__ import annotations

import builtins

import pytest

pytest.importorskip("langcodes")
pytest.importorskip("lingua")

from dots_tts.utils import text as text_utils  # noqa: E402


def test_text_module_does_not_import_tn_eagerly() -> None:
    assert "tn.chinese.normalizer" not in text_utils.__dict__
    assert text_utils.attach_language_tag("hello", "en") == "[EN]hello"


def test_missing_optional_normalizer_has_actionable_error(monkeypatch) -> None:
    original_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name.startswith("tn."):
            raise ImportError("simulated missing WeTextProcessing")
        return original_import(name, *args, **kwargs)

    text_utils.get_english_text_normalizer.cache_clear()
    monkeypatch.setattr(builtins, "__import__", guarded_import)
    with pytest.raises(text_utils.TextNormalizationUnavailableError, match="Windows"):
        text_utils.get_english_text_normalizer()
