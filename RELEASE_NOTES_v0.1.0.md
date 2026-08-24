# T8star-Aix dots.tts v0.1.0

## Included

- Windows 10/11 x64 Electron portable desktop shell.
- Managed CPython 3.10.20 and PyTorch/Torchaudio 2.8.0 + CUDA 12.8 runtime.
- Pinned dots.tts v0.3.1 source and pinned SOAR / MF 2-Steps model revisions.
- Model selection, resumable Hugging Face download, bounded retry, exact size and
  SHA-256 validation, logs, outputs, localhost-only backend and process cleanup.
- Independent `comfyui-dots-tts-T8` v0.1.2 ComfyUI V3 package with six nodes and
  API/UI example workflows.
- Published GitHub repository, GitHub Release and official Comfy Registry metadata
  under Publisher ID `t8star`.

## Windows compatibility patches

- Upstream `gradio==6.17.0` is unavailable from PyPI; the runtime uses 6.17.3, the
  nearest patch release inside the upstream-supported `>=6.17,<7` range.
- WeTextProcessing is optional because pynini has no supported Windows wheel. Its
  imports are lazy and the desktop normalization control is disabled when unavailable.
- PyTorch development linker libraries are removed only from the packaged copy,
  reducing the portable directory by about 2.62 GiB without removing runtime DLLs.

## Supported boundary

- Desktop: Windows x64 + NVIDIA CUDA.
- ComfyUI: Python 3.10-3.12 and Transformers 4.57.x; Python 3.13 is not supported.
- This release covers SOAR and MF 2-Steps TTS. Edit, training, STTS, SRT and multi-role
  authoring are outside the v0.1.0 product boundary.

## Release verification

- MF 2-Steps and SOAR text-only, continuation-clone and audio-only x-vector-clone
  modes all passed real CUDA inference at 48 kHz with no NaN or infinite samples.
- SOAR checked outputs were 3.84 s, 3.20 s and 3.52 s for the three modes.
- The actual ComfyUI V3 loader, generation and release nodes passed an end-to-end
  inference for both model families using the current official Comfy API.
- Node v0.1.2 removes optional process-environment reads that were reported as
  informational findings by the Comfy Registry scanner; default runtime behavior is
  unchanged.
- The pruned packaged runtime detected the RTX 5090 Laptop GPU and completed a real
  CUDA tensor probe.
