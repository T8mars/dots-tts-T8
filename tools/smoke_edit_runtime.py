from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from dots_tts_t8.runtime_manager import RuntimeManager, RuntimeSpec


def main() -> int:
    parser = argparse.ArgumentParser(description="Real dots.tts.edit CUDA smoke test.")
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--source-audio", type=Path, required=True)
    parser.add_argument("--instruction", required=True)
    parser.add_argument("--source-text", default=None)
    parser.add_argument("--target-text", default=None)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20260824)
    args = parser.parse_args()

    manager = RuntimeManager()
    try:
        result = manager.generate_edit(
            RuntimeSpec(
                model_name_or_path=str(args.model_dir.resolve()),
                precision="bfloat16",
                runtime_kind="edit",
            ),
            seed=args.seed,
            source_audio_path=str(args.source_audio.resolve()),
            instruction=args.instruction,
            source_text=args.source_text,
            target_text=args.target_text,
            use_xvector="auto",
            speaker_scale=1.5,
        )
        waveform = result["audio"].detach().float().cpu().squeeze().numpy()
        sample_rate = int(result["sample_rate"])
        if sample_rate != 48_000 or waveform.ndim != 1:
            raise RuntimeError(
                "Edit runtime returned an invalid audio shape or sample rate."
            )
        if not waveform.size or not np.isfinite(waveform).all():
            raise RuntimeError("Edit runtime returned empty or non-finite audio.")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        sf.write(args.output, waveform, sample_rate, subtype="FLOAT")
        report = {
            "output": str(args.output.resolve()),
            "sample_rate": sample_rate,
            "samples": int(waveform.size),
            "seconds": round(waveform.size / sample_rate, 3),
            "peak": float(np.abs(waveform).max()),
            "source_text": result["source_text"],
            "target_text": result["target_text"],
            "source_text_source": result["source_text_source"],
            "target_text_source": result["target_text_source"],
            "time_used": round(float(result["time_used"]), 3),
            "rtf": round(float(result["rtf"]), 4),
        }
        print(json.dumps(report, ensure_ascii=False))
    finally:
        manager.release()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
