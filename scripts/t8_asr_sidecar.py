from __future__ import annotations

import argparse
from pathlib import Path

from dots_tts_t8.asr_sidecar import DISCOVERY_PATH, serve


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the T8 authenticated local ASR sidecar."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--discovery", type=Path, default=DISCOVERY_PATH)
    args = parser.parse_args()
    serve(
        host=args.host,
        port=args.port,
        device=args.device,
        discovery_path=args.discovery,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
