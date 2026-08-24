from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def main() -> int:
    parser = argparse.ArgumentParser(description="Real desktop project smoke test.")
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--prompt-audio", type=Path, required=True)
    args = parser.parse_args()

    from apps.gradio.service import (
        BatchSynthesisRequest,
        GradioAppService,
        SynthesisRequest,
        build_gradio_app_config,
    )

    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    source = output_dir / "desktop-project-smoke.srt"
    source.write_text(
        "1\n00:00:00,000 --> 00:00:02,500\n[旁白] 2026 年发布。\n\n"
        "2\n00:00:03,000 --> 00:00:05,500\n[角色] 这是第二段。\n",
        encoding="utf-8",
    )
    config = build_gradio_app_config(
        model_name_or_path=str(args.model_dir.resolve()),
        execution_mode="generate_stream",
        output_dir=output_dir,
    )
    service = GradioAppService(config)
    sampling = service.sampling_controls()
    base = SynthesisRequest(
        model_name_or_path=config.default_model_name_or_path,
        text="placeholder",
        execution_mode=config.execution_mode,
        language="ZH",
        ode_method=str(sampling["ode_method"]),
        num_steps=int(sampling["num_steps"]),
        guidance_scale=float(sampling["guidance_scale"]),
        seed=20260824,
        long_text_enabled=True,
        max_segment_tokens=120,
        segment_gap_ms=200,
    )
    prompt_path = str(args.prompt_audio.resolve())
    request = BatchSynthesisRequest(
        input_paths=(str(source),),
        base_request=base,
        speaker_mapping=json.dumps(
            {
                "旁白": {"audio": prompt_path, "language": "ZH"},
                "角色": {"audio": prompt_path, "language": "ZH"},
            },
            ensure_ascii=False,
        ),
        pronunciation="2026 => 二零二六",
        max_retries=1,
        resume=True,
        subtitle_fit_mode="shrink",
        audio_formats=("wav", "mp3", "flac"),
        target_lufs=-16.0,
    )
    result = service.generate_batch(request)
    project = result.report["projects"][0]
    if project["succeeded"] != 2 or project["failed"] != 0:
        raise RuntimeError(f"Unexpected project result: {project}")
    if not Path(project["subtitle_path"]).is_file():
        raise RuntimeError("Normalized timeline.srt was not exported.")
    if not Path(result.archive_path).is_file():
        raise RuntimeError("Batch archive was not exported.")
    suffixes = {Path(path).suffix.lower() for path in project["export_paths"]}
    if not {".wav", ".mp3", ".flac"}.issubset(suffixes):
        raise RuntimeError(
            f"Media formats were not exported: {project['export_paths']}"
        )
    timeline = json.loads(Path(project["timeline_path"]).read_text(encoding="utf-8"))
    if timeline.get("subtitle_fit_mode") != "shrink" or not timeline.get("media"):
        raise RuntimeError(f"Project timeline metadata is missing: {timeline}")

    resumed = service.generate_batch(request)
    resumed_project = resumed.report["projects"][0]
    if resumed_project["resumed"] != 2:
        raise RuntimeError(f"Desktop project did not resume: {resumed_project}")
    print(json.dumps(resumed.report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
