from __future__ import annotations

import json

from dots_tts_t8.environment import inspect_environment

if __name__ == "__main__":
    print(json.dumps(inspect_environment().as_dict(), ensure_ascii=False, indent=2))
