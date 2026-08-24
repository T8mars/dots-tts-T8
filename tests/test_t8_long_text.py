from __future__ import annotations

import pytest

from dots_tts_t8.long_text import (
    assemble_speech_audio,
    speech_plan_dict,
    tokenizer_counter,
)
from dots_tts_t8.text_planner import plan_speech

torch = pytest.importorskip("torch")


def test_tokenizer_counter_supports_encode_and_batched_call_results() -> None:
    class EncodeTokenizer:
        def encode(self, text, add_special_tokens=False):
            assert add_special_tokens is False
            return text.split()

    class CallableTokenizer:
        def __call__(self, text, add_special_tokens=False):
            assert add_special_tokens is False
            return {"input_ids": [[1, 2, 3]]}

    assert tokenizer_counter(EncodeTokenizer())("one two") == 2
    assert tokenizer_counter(CallableTokenizer())("ignored") == 3


def test_assemble_speech_audio_inserts_all_planned_silence() -> None:
    plan = plan_speech(
        "<pause=100ms>A。<pause=250ms>B。<pause=50ms>",
        max_tokens=100,
    )
    assembly = assemble_speech_audio(
        plan,
        [torch.ones(100), torch.ones((1, 200))],
        sample_rate=1000,
    )

    assert tuple(assembly.waveform.shape) == (1, 700)
    assert assembly.segment_samples == (100, 200)
    assert assembly.silence_samples == 400
    assert assembly.as_dict()["total_samples"] == 700
    assert speech_plan_dict(plan)["total_silence_ms"] == 400


def test_assemble_speech_audio_rejects_count_mismatch() -> None:
    plan = plan_speech("A。B。", max_tokens=2)

    with pytest.raises(ValueError, match="segment count"):
        assemble_speech_audio(plan, [torch.ones(10)], sample_rate=48_000)
