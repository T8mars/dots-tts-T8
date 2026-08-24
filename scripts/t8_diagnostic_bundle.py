from __future__ import annotations

import argparse
import json
from pathlib import Path

from dots_tts_t8.diagnostics import write_diagnostic_bundle


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create a privacy-bounded T8 support ZIP."
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--log", action="append", default=[])
    args = parser.parse_args()
    output, report = write_diagnostic_bundle(
        args.output,
        app="T8star-Aix dots.tts Desktop",
        version=args.version,
        log_files=args.log,
    )
    print(
        json.dumps(
            {
                "path": str(output),
                "profile": report["environment"]["vram_recommendation"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
