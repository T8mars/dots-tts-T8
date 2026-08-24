from __future__ import annotations

# ruff: noqa: E402,I001 -- optional audio dependencies skip this module in lean CI.

from pathlib import Path
from types import MethodType, SimpleNamespace

import pytest

np = pytest.importorskip("numpy")
sf = pytest.importorskip("soundfile")


def test_gradio_batch_service_resolves_presets_and_fallback(
    tmp_path: Path,
) -> None:
    from apps.gradio.service import (
        BatchSynthesisRequest,
        GradioAppService,
        PromptPreset,
        SynthesisRequest,
        SynthesisResult,
    )

    source = tmp_path / "scene.txt"
    source.write_text("旁白：第一句。\n小明：第二句。", encoding="utf-8")
    preset_audio = tmp_path / "narrator.wav"
    fallback_audio = tmp_path / "fallback.wav"
    sf.write(preset_audio, np.zeros(100, dtype=np.float32), 1000)
    sf.write(fallback_audio, np.zeros(100, dtype=np.float32), 1000)

    service = object.__new__(GradioAppService)
    service.config = SimpleNamespace(
        output_dir=tmp_path / "output",
        prompt_presets=(
            PromptPreset("narrator", str(preset_audio), "narrator transcript"),
        ),
    )
    service.config.output_dir.mkdir()
    service._normalize_request = MethodType(lambda self, request: request, service)
    calls: list[tuple[str, str | None, str | None, int]] = []

    def fake_generate(self, request):
        calls.append(
            (
                request.text,
                request.prompt_audio_path,
                request.prompt_text,
                request.seed,
            )
        )
        path = self.config.output_dir / f"generated-{len(calls)}.wav"
        sf.write(path, np.ones(100, dtype=np.float32) * 0.1, 1000)
        return SynthesisResult(str(path), {"seed": request.seed}, "ok")

    service.generate = MethodType(fake_generate, service)
    result = service.generate_batch(
        BatchSynthesisRequest(
            input_paths=(str(source),),
            base_request=SynthesisRequest(
                model_name_or_path="model",
                text="placeholder",
                prompt_audio_path=str(fallback_audio),
                prompt_text="fallback transcript",
                seed=20,
            ),
            speaker_mapping='{"旁白":"narrator"}',
            pronunciation="第一 => 第壹",
            max_retries=1,
            resume=True,
        )
    )

    assert calls == [
        ("第壹句。", str(preset_audio), "narrator transcript", 20),
        ("第二句。", str(fallback_audio), "fallback transcript", 21),
    ]
    assert Path(result.archive_path).is_file()
    assert result.report["projects"][0]["succeeded"] == 2
