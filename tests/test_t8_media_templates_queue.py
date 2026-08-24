from __future__ import annotations

# ruff: noqa: E402,I001 -- optional audio dependencies skip this module in lean CI.

import json
import subprocess
import threading
import time
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
sf = pytest.importorskip("soundfile")

from dots_tts_t8.media import (
    export_project_media,
    find_ffmpeg,
    fit_audio_to_duration,
)
from dots_tts_t8.production import (
    BatchControl,
    GeneratedAudio,
    ProductionRunner,
    ProductionCancelled,
    build_production_plan,
    run_batch_production,
)
from dots_tts_t8.templates import (
    parse_project_template,
    parse_voice_library,
    save_project_template,
    save_voice_library,
)


def test_subtitle_fit_modes_preserve_pitch_length_contract() -> None:
    sample_rate = 8000
    time_axis = np.arange(sample_rate * 2, dtype=np.float32) / sample_rate
    tone = np.sin(2 * np.pi * 220 * time_axis).astype(np.float32) * 0.1

    shrunk = fit_audio_to_duration(tone, sample_rate, 1000, mode="shrink")
    assert shrunk.output_samples == sample_rate
    assert shrunk.time_stretch_rate == pytest.approx(2.0)
    assert shrunk.original_samples == sample_rate * 2

    unchanged = fit_audio_to_duration(tone, sample_rate, 1000, mode="none")
    assert unchanged.output_samples == sample_rate * 2
    trimmed = fit_audio_to_duration(tone, sample_rate, 1000, mode="trim")
    assert trimmed.output_samples == sample_rate
    assert trimmed.trimmed_samples == sample_rate


def test_project_timeline_records_automatic_subtitle_fit(tmp_path: Path) -> None:
    plan = build_production_plan(
        "fit.srt",
        "1\n00:00:00,000 --> 00:00:01,000\n[旁白] 超长语音。\n",
    )
    source = tmp_path / "source.wav"
    sf.write(source, np.ones(16000, dtype=np.float32) * 0.05, 8000)

    result = ProductionRunner(tmp_path / "projects").run(
        plan,
        lambda *_args: GeneratedAudio(str(source)),
        subtitle_fit_mode="shrink",
    )
    audio, sample_rate = sf.read(result.audio_path)
    timeline = json.loads(Path(result.timeline_path).read_text(encoding="utf-8"))
    segment = timeline["segments"][0]
    assert sample_rate == 8000
    assert audio.shape[0] == 8000
    assert segment["original_generated_duration_ms"] == 2000
    assert segment["generated_duration_ms"] == 1000
    assert segment["overflow_ms"] == 0
    assert segment["fit"]["time_stretch_rate"] == pytest.approx(2.0)


def test_voice_library_and_project_template_round_trip(tmp_path: Path) -> None:
    voices = {
        "旁白": {"audio": "voices/narrator.wav", "transcript": "参考文本"},
        "小明": {"audio": "voices/boy.wav", "language": "ZH"},
    }
    library_path = save_voice_library(tmp_path, "中文角色", voices)
    library = parse_voice_library(library_path)
    assert library.name == "中文角色"
    assert set(library.voices) == {"旁白", "小明"}

    template_path = save_project_template(
        tmp_path,
        "第一集",
        voices=library_path,
        pronunciation="T8 => T 八",
        settings={"subtitle_fit_mode": "shrink", "audio_formats": ["wav", "flac"]},
    )
    template = parse_project_template(template_path)
    assert template.name == "第一集"
    assert template.pronunciation == "T8 => T 八"
    assert template.settings["audio_formats"] == ["wav", "flac"]


def test_batch_control_pauses_resumes_and_cancels() -> None:
    control = BatchControl()
    control.pause()
    completed = threading.Event()

    def wait_at_checkpoint() -> None:
        control.checkpoint()
        completed.set()

    worker = threading.Thread(target=wait_at_checkpoint)
    worker.start()
    time.sleep(0.05)
    assert not completed.is_set()
    assert control.resume() == "running"
    worker.join(timeout=2)
    assert completed.is_set()
    control.cancel()
    with pytest.raises(ProductionCancelled):
        control.checkpoint()


def test_failed_only_retry_preserves_successes_and_original_seed(
    tmp_path: Path,
) -> None:
    good = tmp_path / "a.txt"
    bad = tmp_path / "b.txt"
    good.write_text("正常文本", encoding="utf-8")
    bad.write_text("失败文本", encoding="utf-8")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    allow_bad = False
    calls: list[tuple[str, int]] = []

    def generate(segment, _voice, seed):
        nonlocal allow_bad
        calls.append((segment.text, seed))
        if segment.text == "失败文本" and not allow_bad:
            raise RuntimeError("planned failure")
        output = scratch / f"{len(calls)}.wav"
        sf.write(output, np.ones(200, dtype=np.float32) * 0.1, 1000)
        return GeneratedAudio(str(output))

    first = run_batch_production(
        [good, bad], tmp_path / "projects", generate, seed=50, max_retries=0
    )
    assert len(first.projects) == 1
    assert len(first.failures) == 1
    allow_bad = True
    calls.clear()
    retried = run_batch_production(
        [good, bad],
        tmp_path / "projects",
        generate,
        seed=50,
        max_retries=0,
        retry_failed_only=True,
    )
    assert len(retried.projects) == 2
    assert not retried.failures
    assert calls == [("失败文本", 100050)]
    manifest = json.loads(Path(retried.manifest_path).read_text(encoding="utf-8"))
    assert manifest["retry_failed_only"] is True


def test_ffmpeg_lufs_formats_and_video_remux(tmp_path: Path) -> None:
    try:
        ffmpeg = find_ffmpeg()
    except FileNotFoundError:
        pytest.skip("FFmpeg is not installed")
    sample_rate = 48000
    time_axis = np.arange(sample_rate, dtype=np.float32) / sample_rate
    source = tmp_path / "master.wav"
    sf.write(source, np.sin(2 * np.pi * 440 * time_axis) * 0.05, sample_rate)
    video = tmp_path / "input.mp4"
    command = [
        str(ffmpeg),
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=black:s=320x240:d=1",
        "-c:v",
        "mpeg4",
        "-pix_fmt",
        "yuv420p",
        str(video),
    ]
    subprocess.run(command, check=True, capture_output=True)
    result = export_project_media(
        source,
        audio_formats=("wav", "mp3", "flac"),
        target_lufs=-16.0,
        video_path=video,
        ffmpeg_path=ffmpeg,
    )
    assert Path(result.primary_audio_path).is_file()
    assert sf.info(result.primary_audio_path).samplerate == sample_rate
    assert result.normalized_audio_path
    assert result.video_path and Path(result.video_path).is_file()
    assert {Path(path).suffix for path in result.export_paths} >= {
        ".wav",
        ".mp3",
        ".flac",
        ".mp4",
    }
    assert result.loudness and "input_i" in result.loudness
