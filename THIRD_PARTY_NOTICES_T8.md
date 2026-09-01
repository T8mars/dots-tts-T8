# Third-Party Notices · T8star-Aix dots.tts integration

This distribution contains or interfaces with the following major components:

- dots.tts v0.3.1, commit `09235d55005c61867d3b94aeb6e13eede919a0a3` —
  dots.tts Team — Apache License 2.0.
- Official `dots-studio/dots.tts-soar` and `dots-studio/dots.tts-mf-2steps`
  checkpoints are downloaded separately and are identified by their model cards as
  Apache-2.0. They are not embedded in the runtime archive.
- Electron 43.3.0 — OpenJS Foundation and Electron contributors — MIT License.
- PyTorch / Torchaudio 2.8.0 — PyTorch contributors — BSD-style license.
- Transformers 5.16.1 and Hugging Face Hub — Hugging Face contributors — Apache-2.0.
- Gradio 6.17.3 — Gradio contributors — Apache-2.0.
- Qwen ASR 0.0.6 — Qwen Team and contributors — Apache-2.0. The package is
  included in the Windows runtime and is an optional manual dependency for the
  ComfyUI node.
- Official `Qwen/Qwen3-ASR-0.6B-hf` and `Qwen/Qwen3-ForcedAligner-0.6B-hf`
  checkpoints — Qwen Team — Apache-2.0. They are downloaded separately at fixed
  revisions, validated from `manifests/qwen_asr_models.json`, and are not embedded
  in the runtime archive.
- FFmpeg `n8.1.2-44-g7c533d0f86-20260823` LGPL shared build — FFmpeg
  contributors and BtbN/FFmpeg-Builds — GNU Lesser General Public License v3
  or later. The Windows integration invokes it as a separate process for EBU R128
  loudness normalization, MP3/FLAC export and video remux. Its `LICENSE.txt`, shared
  DLLs and exact archive/file SHA-256 manifest are included under `ffmpeg/` and
  `manifests/ffmpeg_windows.json`. Corresponding sources are available from
  https://github.com/FFmpeg/FFmpeg and build scripts from
  https://github.com/BtbN/FFmpeg-Builds.
- ffmpeg-python 0.2.0 — Karl Kroening and contributors — Apache License 2.0.
  It builds typed FFmpeg media graphs and launches the separately distributed
  FFmpeg executable without a command shell.

The packaged Python environment retains each installed distribution's `.dist-info`
metadata and license files where supplied. Electron's license and notices are retained
next to the executable. The integration's Apache-2.0 license is included as `LICENSE`.

The original upstream repository is https://github.com/studio-dots-ai/dots.tts.
