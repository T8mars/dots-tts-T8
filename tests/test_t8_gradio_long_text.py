from __future__ import annotations

from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")


def test_gradio_long_text_generation_uses_deterministic_segment_seeds(
    monkeypatch,
) -> None:
    from apps.gradio.service import GradioAppService, SynthesisRequest

    class Tokenizer:
        def encode(self, text, add_special_tokens=False):
            assert add_special_tokens is False
            return list(text)

    calls: list[str] = []

    class Runtime:
        sample_rate = 1000
        model = SimpleNamespace(tokenizer=Tokenizer())

        def generate(self, **kwargs):
            calls.append(kwargs["text"])
            return {
                "fid": kwargs["text"],
                "audio": torch.ones((1, 100)),
                "sample_rate": 1000,
                "time_used": 0.01,
                "rtf": 0.1,
            }

    service = object.__new__(GradioAppService)
    monkeypatch.setattr(
        service,
        "_build_stream_request_id",
        lambda runtime, request: "request-id",
    )
    result = service._run_long_text_generation(
        Runtime(),
        SynthesisRequest(
            model_name_or_path="test/model",
            text="A。<pause=250ms>B。",
            execution_mode="generate",
            seed=7,
            max_segment_tokens=2,
            segment_gap_ms=200,
        ),
    )

    assert calls == ["A。", "B。"]
    assert result["segment_seeds"] == [7, 8]
    assert result["assembly"]["total_samples"] == 450
    assert result["assembly"]["silence_samples"] == 250


@pytest.mark.parametrize(
    ("max_segment_tokens", "segment_gap_ms", "message"),
    [(0, 200, "max_segment_tokens"), (120, -1, "segment_gap_ms")],
)
def test_gradio_long_text_controls_are_validated(
    max_segment_tokens: int,
    segment_gap_ms: int,
    message: str,
) -> None:
    from apps.gradio.service import GradioAppService, SynthesisRequest

    service = object.__new__(GradioAppService)
    with pytest.raises(ValueError, match=message):
        service._normalize_request(
            SynthesisRequest(
                model_name_or_path="test/model",
                text="hello",
                max_segment_tokens=max_segment_tokens,
                segment_gap_ms=segment_gap_ms,
            )
        )
