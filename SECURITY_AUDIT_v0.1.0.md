# Build and security audit · v0.1.0

- Electron renderer: `contextIsolation=true`, `nodeIntegration=false`, sandbox enabled.
- Backend binds only `127.0.0.1` on a dynamic port.
- IPC accepts only local file and active localhost senders; external navigation is denied.
- Model repositories and revisions are pinned; critical model files have SHA-256 values.
- Model download retries are bounded and downloaded files are validated before use.
- Models are never deserialized from an unvalidated arbitrary repository identifier.
- Production npm audit: 0 vulnerabilities on 2026-08-23.
- Forge build dependencies report 25 development-only advisories. They are not copied
  into the packaged application; forced downgrade/fix was not applied.
- Packaged Electron zip is verified against the checksum shipped by the official
  `electron@43.3.0` npm package.
- Packaged Python/CUDA runtime passed import and real CUDA tensor probes after pruning.
- MF 2-Steps and SOAR text synthesis, continuation cloning, audio-only x-vector
  cloning and actual ComfyUI V3 node chains produced finite 48 kHz audio.
- The ComfyUI Registry package passes the official `comfy node validate` configuration
  and security checks and contains no runtime package installer.

The package is unsigned. Windows may show a SmartScreen warning until a trusted code-
signing certificate is used for future releases.
