from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from dots_tts.runtime import DotsTtsRuntime
from dots_tts.utils.util import seed_everything


def write_checked(result: dict, output: Path) -> dict:
    waveform = result["audio"].detach().float().cpu().squeeze().numpy()
    sample_rate = int(result["sample_rate"])
    if sample_rate != 48000 or waveform.ndim != 1 or not np.isfinite(waveform).all():
        raise RuntimeError("Invalid clone smoke-test audio.")
    output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(output, waveform, sample_rate)
    return {
        "output": str(output.resolve()),
        "sample_rate": sample_rate,
        "samples": int(waveform.shape[0]),
        "seconds": waveform.shape[0] / sample_rate,
        "peak": float(np.abs(waveform).max()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Real dots.tts clone-mode smoke test.")
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--prompt-audio", type=Path, required=True)
    parser.add_argument("--prompt-text", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--output-prefix",
        default=None,
        help="Output filename prefix; defaults to the model directory name.",
    )
    args = parser.parse_args()

    runtime = DotsTtsRuntime.from_pretrained(
        str(args.model_dir.resolve()), precision="bfloat16"
    )
    output_prefix = args.output_prefix or args.model_dir.resolve().name
    seed_everything(20260822)
    text_only = runtime.generate(
        text="SOAR 模型已经通过真实文本转语音验证。",
        language="ZH",
    )
    seed_everything(20260823)
    continuation = runtime.generate(
        text="续写克隆模式已经通过真实推理验证。",
        prompt_audio_path=str(args.prompt_audio.resolve()),
        prompt_text=args.prompt_text,
        language="ZH",
    )
    seed_everything(20260824)
    xvector = runtime.generate(
        text="仅音频音色克隆模式也已经验证完成。",
        prompt_audio_path=str(args.prompt_audio.resolve()),
        prompt_text=None,
        language="ZH",
    )
    report = {
        "text_only": write_checked(
            text_only, args.output_dir / f"{output_prefix}-text-only-smoke.wav"
        ),
        "continuation_clone": write_checked(
            continuation,
            args.output_dir / f"{output_prefix}-continuation-clone-smoke.wav",
        ),
        "xvector_clone": write_checked(
            xvector, args.output_dir / f"{output_prefix}-xvector-clone-smoke.wav"
        ),
    }
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
