from __future__ import annotations

import pytest

from dots_tts_t8.text_planner import plan_speech


def test_explicit_pause_is_applied_before_next_segment() -> None:
    plan = plan_speech("第一句。<pause=0.8>第二句。", max_tokens=120)

    assert [segment.text for segment in plan.segments] == ["第一句。", "第二句。"]
    assert plan.segments[1].silence_before_ms == 800
    assert plan.total_explicit_silence_ms == 800


def test_leading_and_trailing_pause_are_preserved() -> None:
    plan = plan_speech("<pause=500ms>Hello.<pause=1.25s>")

    assert plan.leading_silence_ms == 500
    assert plan.trailing_silence_ms == 1250
    assert len(plan.segments) == 1


def test_adjacent_and_extreme_pauses_are_bounded() -> None:
    plan = plan_speech("A。<pause=45s><pause=999999999999999999999999999999s>B。")

    assert plan.segments[1].silence_before_ms == 60_000


def test_long_cjk_text_splits_without_dropping_text() -> None:
    text = "这是一个用于验证中文长文本切分的句子没有空格"
    plan = plan_speech(text, max_tokens=8)

    assert "".join(segment.text for segment in plan.segments) == text
    assert all(segment.token_count <= 8 for segment in plan.segments)


def test_model_token_counter_can_be_injected() -> None:
    plan = plan_speech(
        "one two three four five six",
        max_tokens=2,
        count_tokens=lambda value: len(value.split()),
    )

    assert [segment.text for segment in plan.segments] == [
        "one two",
        "three four",
        "five six",
    ]


@pytest.mark.parametrize("max_tokens", [0, -1])
def test_invalid_token_limit_is_rejected(max_tokens: int) -> None:
    with pytest.raises(ValueError, match="max_tokens"):
        plan_speech("hello", max_tokens=max_tokens)
