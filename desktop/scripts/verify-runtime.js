const fs = require("node:fs");
const crypto = require("node:crypto");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const desktopRoot = path.resolve(__dirname, "..");
const outRoot = path.join(desktopRoot, "out", "T8star-Aix-dots-tts-win32-x64");
const resources = path.join(outRoot, "resources");
if (!fs.existsSync(resources)) {
  console.error(`Packaged resources do not exist: ${resources}`);
  process.exit(1);
}

const pythonFolder = fs.readdirSync(resources).find((name) =>
  fs.existsSync(path.join(resources, name, "python.exe"))
);
if (!pythonFolder) {
  console.error("Bundled Python runtime was not found.");
  process.exit(1);
}
for (const relative of [
  "src/dots_tts/runtime.py",
  "src/dots_tts/edit_runtime.py",
  "src/dots_tts_t8/model_catalog.py",
  "src/dots_tts_t8/timeline.py",
  "src/dots_tts_t8/transcription.py",
  "src/dots_tts_t8/asr_sidecar.py",
  "src/dots_tts_t8/diagnostics.py",
  "apps/gradio/app.py",
  "apps/edit_playground/app.py",
  "apps/edit_playground/frontend/dist/index.html",
  "manifests/dots_tts_models.json",
  "manifests/ffmpeg_windows.json",
  "manifests/qwen_asr_models.json",
  "ffmpeg/bin/ffmpeg.exe",
  "ffmpeg/LICENSE.txt",
  "t8_apply_update.py",
  "t8_asr_sidecar.py",
  "t8_diagnostic_bundle.py",
  "T8_UPSTREAM_BASELINE.json",
  "README_T8_INTEGRATION.md",
  "THIRD_PARTY_NOTICES_T8.md",
  "DISCLAIMER_T8.md",
  "RELEASE_NOTES_v0.6.1.md",
  "SECURITY_AUDIT_v0.6.1.md",
  "t8-windows.txt",
  "LICENSE"
]) {
  if (!fs.existsSync(path.join(resources, ...relative.split("/")))) {
    console.error(`Packaged resource is missing: ${relative}`);
    process.exit(1);
  }
}
if (fs.existsSync(path.join(resources, "apps", "edit_playground", "frontend", "node_modules"))) {
  console.error("Packaged Edit frontend still contains build-only node_modules.");
  process.exit(1);
}

const ffmpegManifest = JSON.parse(
  fs.readFileSync(path.join(resources, "manifests", "ffmpeg_windows.json"), "utf8")
);
for (const file of ffmpegManifest.files) {
  const candidate = path.join(resources, "ffmpeg", ...file.path.split("/"));
  if (!fs.existsSync(candidate)) {
    console.error(`Bundled FFmpeg file is missing: ${file.path}`);
    process.exit(1);
  }
  const bytes = fs.readFileSync(candidate);
  const digest = crypto.createHash("sha256").update(bytes).digest("hex");
  if (bytes.length !== Number(file.size) || digest !== file.sha256) {
    console.error(`Bundled FFmpeg file failed validation: ${file.path}`);
    process.exit(1);
  }
}
const ffmpegExe = path.join(resources, "ffmpeg", "bin", "ffmpeg.exe");
const ffmpegCheck = spawnSync(ffmpegExe, ["-version"], { encoding: "utf8" });
if (
  ffmpegCheck.status !== 0 ||
  !ffmpegCheck.stdout.includes(ffmpegManifest.version) ||
  ffmpegCheck.stdout.includes("--enable-gpl")
) {
  console.error("Bundled FFmpeg LGPL runtime validation failed.");
  console.error(ffmpegCheck.stdout);
  console.error(ffmpegCheck.stderr);
  process.exit(ffmpegCheck.status || 1);
}

const pythonExe = path.join(resources, pythonFolder, "python.exe");
const sitePackages = path.join(resources, "site-packages");
const sourceRoot = path.join(resources, "src");
const torchLibraries = path.join(sitePackages, "torch", "lib");
const linkerLibraries = fs
  .readdirSync(torchLibraries)
  .filter((name) => name.toLowerCase().endsWith(".lib"));
if (linkerLibraries.length) {
  console.error(`Packaged runtime still contains ${linkerLibraries.length} development linker libraries.`);
  process.exit(1);
}
const check = spawnSync(pythonExe, ["-c", [
  "import json, sys",
  `sys.path[:0] = [r'${sourceRoot}', r'${sitePackages}']`,
  "import torch, gradio, transformers, dots_tts, dots_tts_t8",
  "assert torch.cuda.is_available(), 'Packaged CUDA runtime is unavailable'",
  "probe = torch.ones(8, device='cuda', dtype=torch.float32).sum().item()",
  "assert transformers.__version__ == '5.16.1'",
  "assert dots_tts_t8.__version__ == '0.6.1'",
  "print(json.dumps({'torch': torch.__version__, 'cuda': torch.version.cuda, 'gpu': torch.cuda.get_device_name(0), 'probe': probe, 'gradio': gradio.__version__, 'transformers': transformers.__version__, 'asr_backend': 'transformers-native', 't8': dots_tts_t8.__version__}))"
].join("; ")], {
  encoding: "utf8",
  env: Object.assign(
    Object.fromEntries(
      Object.entries(process.env).filter(([key]) => !key.toUpperCase().startsWith("PYTHON"))
    ),
    {
      PYTHONUTF8: "1",
      PYTHONNOUSERSITE: "1",
      PYTHONDONTWRITEBYTECODE: "1",
      PYTHONPATH: [sourceRoot, sitePackages].join(path.delimiter)
    }
  )
});
if (check.status !== 0) {
  console.error(check.stdout);
  console.error(check.stderr);
  process.exit(check.status || 1);
}
console.log(`Packaged runtime OK: ${check.stdout.trim()}`);
