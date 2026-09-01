from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path


def load_nodes(node_root: Path):
    package_name = "_dots_tts_t8_real_smoke"
    package = importlib.util.module_from_spec(
        importlib.util.spec_from_loader(package_name, loader=None, is_package=True)
    )
    package.__path__ = [str(node_root)]
    sys.modules[package_name] = package
    spec = importlib.util.spec_from_file_location(
        f"{package_name}.nodes_v3", node_root / "nodes_v3.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def main() -> int:
    parser = argparse.ArgumentParser(description="Real ComfyUI V3 dots.tts smoke test.")
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument(
        "--model-key", choices=("soar", "mf-2steps"), default="mf-2steps"
    )
    parser.add_argument("--comfy-api-root", type=Path, required=True)
    parser.add_argument("--comfy-site-packages", type=Path, default=None)
    parser.add_argument(
        "--node-root",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "comfyui-dots-tts-T8",
        help="Node source/package root to validate.",
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--prompt-audio", type=Path, default=None)
    parser.add_argument("--prompt-text", default="")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--long-text",
        action="store_true",
        help="Exercise the tokenizer-aware long-text V3 node with an explicit pause.",
    )
    mode.add_argument(
        "--project",
        action="store_true",
        help="Exercise SRT timeline, pronunciation and resumable project rendering.",
    )
    mode.add_argument(
        "--asr-audio",
        type=Path,
        help="Exercise real Qwen3-ASR timestamps and CAM++ speaker diarization.",
    )
    parser.add_argument(
        "--expect-resume",
        action="store_true",
        help="Reuse an existing project checkpoint and require every cue to resume.",
    )
    args = parser.parse_args()

    sys.path.insert(0, str(args.comfy_api_root.resolve()))
    comfy_site_packages = (
        str(args.comfy_site_packages.resolve()) if args.comfy_site_packages else None
    )
    if comfy_site_packages:
        sys.path.append(comfy_site_packages)

    node_root = args.node_root.resolve()
    if not (node_root / "nodes_v3.py").is_file():
        raise FileNotFoundError(f"Invalid ComfyUI node root: {node_root}")
    module = load_nodes(node_root)
    import folder_paths

    folder_paths.add_model_folder_path(
        "TTS", str(args.model_dir.resolve().parent), is_default=False
    )
    model_names = {
        "soar": "dots.tts SOAR · Quality [soar]",
        "mf-2steps": "dots.tts MF 2-Steps · Fast [mf-2steps]",
    }
    loader_output = module.T8DotsTTSModelLoader.execute(
        model_name=model_names[args.model_key],
        precision="bfloat16",
        optimize=False,
        release_after_run=False,
        verify_hashes=True,
        custom_model_path=str(args.model_dir.resolve()),
    )
    voice = None
    if args.prompt_audio is not None:
        import soundfile as sf
        import torch

        prompt_waveform, prompt_sample_rate = sf.read(
            args.prompt_audio.resolve(), dtype="float32", always_2d=True
        )
        prompt_audio = {
            "waveform": torch.from_numpy(prompt_waveform.T).unsqueeze(0),
            "sample_rate": int(prompt_sample_rate),
        }
        voice = module.T8DotsTTSVoicePrompt.execute(
            audio=prompt_audio,
            transcript=args.prompt_text,
            language="ZH",
        )[0]
    if args.asr_audio is not None:
        import soundfile as sf
        import torch

        asr_waveform, asr_sample_rate = sf.read(
            args.asr_audio.resolve(), dtype="float32", always_2d=True
        )
        asr_audio = {
            "waveform": torch.from_numpy(asr_waveform.T).unsqueeze(0),
            "sample_rate": int(asr_sample_rate),
        }
        asr_output = module.T8DotsTTSTranscribe.execute(
            audio=asr_audio,
            language="auto",
            diarize=True,
            speaker_count=1,
            similarity_threshold=0.72,
            asr_model="Qwen/Qwen3-ASR-0.6B-hf",
            aligner_model="Qwen/Qwen3-ForcedAligner-0.6B-hf",
            device="cuda:0",
            speaker_model=loader_output[0],
        )
        report = json.loads(asr_output[2])
        if not report.get("segments") or not report.get("srt"):
            raise RuntimeError(f"ASR output is incomplete: {report}")
        first = report["segments"][0]
        if first["end_ms"] <= first["start_ms"]:
            raise RuntimeError(f"ASR timestamps are invalid: {first}")
        if first.get("speaker") != "说话人1":
            raise RuntimeError(f"CAM++ diarization was not applied: {first}")
        normalized = module.T8DotsTTSTimeline.execute(
            timeline=asr_output[1], input_format="json"
        )
        if "-->" not in normalized[0]:
            raise RuntimeError("Timeline node did not emit normalized SRT.")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(asr_output[0], encoding="utf-8")
        released = module.T8DotsTTSRelease.execute(loader_output[0])[0]
        print(
            json.dumps(
                {
                    "output": str(args.output.resolve()),
                    "asr": report,
                    "release": json.loads(released),
                },
                ensure_ascii=False,
            )
        )
        return 0
    if args.project:
        speaker_map = module.SpeakerVoiceMap({}, fallback=voice)
        generation_output = module.T8DotsTTSProject.execute(
            model=loader_output[0],
            source_text=(
                "1\n00:00:00,000 --> 00:00:02,500\n"
                "[旁白] 2026 年发布。\n\n"
                "2\n00:00:03,000 --> 00:00:05,500\n"
                "[旁白] 这是第二段。"
            ),
            project_name="real-project-smoke.srt",
            project_kind="subtitle",
            language="ZH",
            seed=20260823,
            pronunciation="2026 => 二零二六",
            max_segment_tokens=120,
            segment_gap_ms=200,
            max_retries=1,
            resume=args.expect_resume,
            output_dir=str((args.output.parent / "project-cache").resolve()),
            subtitle_fit_mode="shrink",
            audio_formats="wav,flac",
            target_lufs=-16.0,
            speaker_map=speaker_map,
        )
    elif args.long_text:
        generation_output = module.T8DotsTTSLongText.execute(
            model=loader_output[0],
            text="这是长文本节点的第一段。<pause=350ms>这是长文本节点的第二段。",
            language="ZH",
            seed=20260823,
            max_segment_tokens=120,
            segment_gap_ms=200,
            voice=voice,
        )
    else:
        generation_output = module.T8DotsTTSGenerate.execute(
            model=loader_output[0],
            text="这是 ComfyUI V3 节点的端到端真实推理测试。",
            language="ZH",
            seed=20260823,
            voice=voice,
        )
    audio = generation_output[0]
    waveform = audio["waveform"]
    if waveform.ndim != 3 or waveform.shape[0] != 1 or waveform.shape[1] != 1:
        raise RuntimeError(f"Unexpected ComfyUI AUDIO shape: {tuple(waveform.shape)}")
    if int(audio["sample_rate"]) != 48000:
        raise RuntimeError(f"Unexpected sample rate: {audio['sample_rate']}")
    if not bool(waveform.isfinite().all()):
        raise RuntimeError("Generated waveform contains NaN or Inf.")
    generation_info = json.loads(generation_output[1])
    if args.project:
        project = generation_info["project"]
        if project["succeeded"] != 2 or project["failed"] != 0:
            raise RuntimeError(f"Unexpected project result: {project}")
        if args.expect_resume and project["resumed"] != 2:
            raise RuntimeError(f"Project did not resume all cues: {project}")
        timeline = generation_info["timeline"]
        if len(timeline["segments"]) != 2:
            raise RuntimeError(f"Unexpected project timeline: {timeline}")
        if timeline["segments"][0]["text"] != "二零二六 年发布。":
            raise RuntimeError("Pronunciation override was not applied.")
        if timeline.get("subtitle_fit_mode") != "shrink":
            raise RuntimeError("Subtitle fitting metadata was not exported.")
        suffixes = {Path(path).suffix for path in project["export_paths"]}
        if ".flac" not in suffixes or not timeline.get("media"):
            raise RuntimeError(f"Media exports are incomplete: {project}")
    elif args.long_text:
        if len(generation_info["plan"]["segments"]) != 2:
            raise RuntimeError(f"Unexpected long-text plan: {generation_info['plan']}")
        if generation_info["assembly"]["silence_samples"] != 16_800:
            raise RuntimeError(
                f"Explicit pause was not preserved: {generation_info['assembly']}"
            )

    import soundfile as sf

    args.output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(args.output, waveform.squeeze().cpu().numpy(), audio["sample_rate"])
    released = module.T8DotsTTSRelease.execute(loader_output[0])[0]
    print(
        json.dumps(
            {
                "output": str(args.output.resolve()),
                "shape": list(waveform.shape),
                "sample_rate": audio["sample_rate"],
                "generation": generation_info,
                "release": json.loads(released),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
