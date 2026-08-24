from __future__ import annotations

import argparse
import json
from pathlib import Path

from dots_tts_t8.model_catalog import ModelCatalog
from dots_tts_t8.model_download import download_model


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download a pinned T8 dots.tts model.")
    parser.add_argument("--model", choices=ModelCatalog.load().keys(), required=True)
    parser.add_argument("--target-root", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, default=None)
    parser.add_argument(
        "--endpoint",
        default=None,
        help="Optional Hugging Face-compatible endpoint, e.g. https://hf-mirror.com",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    def emit(payload: dict) -> None:
        print(json.dumps(payload, ensure_ascii=False), flush=True)

    path, _report = download_model(
        args.model,
        args.target_root,
        cache_dir=args.cache_dir,
        endpoint=args.endpoint,
        progress=emit,
    )
    print(json.dumps({"event": "ready", "path": str(path)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
