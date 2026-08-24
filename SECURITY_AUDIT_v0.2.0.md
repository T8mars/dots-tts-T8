# Build and security audit · v0.2.0

- Electron renderer: `contextIsolation=true`, `nodeIntegration=false`, sandbox enabled.
- Backend binds only `127.0.0.1` on a dynamic port; external navigation is denied.
- Model repositories and revisions remain pinned and critical files retain SHA-256 checks.
- Long-text planning is local and deterministic; it performs no network, package-manager
  or arbitrary file operation.
- Explicit pauses accept only numeric seconds/milliseconds and are clamped to 60 seconds.
- ComfyUI node import does not load a model, initialize CUDA, download files or invoke pip.
- Segment generation reuses one validated model handle and one temporary prompt WAV; the
  temporary directory is removed after the complete request.
- Assembled audio is converted to float32 CPU tensors and rejected if it contains NaN/Inf.
- The node dependency list does not install or replace Torch, Torchaudio, Torchvision,
  Transformers, Pydantic or NumPy.
- SOAR and MF 2-Steps long-text V3 chains produced finite 48 kHz audio with an exact
  350ms zero-valued pause during real CUDA inference.

The package is unsigned. Windows may show a SmartScreen warning until a trusted
code-signing certificate is used.
