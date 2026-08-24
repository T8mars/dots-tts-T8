from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def main() -> int:
    parser = argparse.ArgumentParser(description="Real desktop long-text smoke test.")
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    from apps.gradio.service import (
        GradioAppService,
        SynthesisRequest,
        build_gradio_app_config,
    )

    config = build_gradio_app_config(
        model_name_or_path=str(args.model_dir.resolve()),
        execution_mode="generate_stream",
        output_dir=args.output_dir.resolve(),
    )
    service = GradioAppService(config)
    sampling = service.sampling_controls()
    result = service.generate(
        SynthesisRequest(
            model_name_or_path=config.default_model_name_or_path,
            text="这是桌面端长文本的第一段。<pause=350ms>这是桌面端长文本的第二段。",
            execution_mode=config.execution_mode,
            language="ZH",
            ode_method=str(sampling["ode_method"]),
            num_steps=int(sampling["num_steps"]),
            guidance_scale=float(sampling["guidance_scale"]),
            seed=20260823,
            long_text_enabled=True,
            max_segment_tokens=120,
            segment_gap_ms=200,
        )
    )
    metrics = result.metrics
    if metrics["sample_rate"] != 48_000:
        raise RuntimeError(f"Unexpected sample rate: {metrics['sample_rate']}")
    if metrics["segment_count"] != 2:
        raise RuntimeError(f"Unexpected segment plan: {metrics['plan']}")
    if metrics["assembly"]["silence_samples"] != 16_800:
        raise RuntimeError(f"Explicit pause was not preserved: {metrics['assembly']}")
    print(json.dumps(metrics, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
