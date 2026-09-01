const fs = require("node:fs");
const path = require("node:path");
const electronChecksums = require("electron/checksums.json");
const {
  pruneEditFrontendDependencies,
  pruneRuntimeLibraries
} = require("./scripts/prune-runtime");
const { windowsSigningOptions } = require("./signing");

const projectRoot = path.resolve(__dirname, "..");

function resolvePythonRuntime() {
  const managedPython = path.join(projectRoot, ".python");
  if (!fs.existsSync(managedPython)) {
    throw new Error("Managed Python is missing. Run tools/prepare_windows_runtime.ps1 first.");
  }
  const candidate = fs
    .readdirSync(managedPython, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map((entry) => path.join(managedPython, entry.name))
    .find((entry) => fs.existsSync(path.join(entry, "python.exe")));
  if (!candidate) throw new Error("python.exe was not found under .python/.");
  return fs.realpathSync(candidate);
}

const pythonRuntime = resolvePythonRuntime();
const sitePackages = path.join(projectRoot, ".runtime-venv", "Lib", "site-packages");
if (!fs.existsSync(sitePackages)) {
  throw new Error(".runtime-venv/Lib/site-packages is missing.");
}
const windowsSign = windowsSigningOptions();
const editFrontend = path.join(
  projectRoot,
  "apps",
  "edit_playground",
  "frontend",
  "dist",
  "index.html"
);
if (!fs.existsSync(editFrontend)) {
  throw new Error(
    "Edit Playground frontend is missing. Run npm ci && npm run build in apps/edit_playground/frontend."
  );
}

module.exports = {
  packagerConfig: {
    name: "T8star-Aix-dots-tts",
    executableName: "T8star-Aix-dots-tts",
    asar: true,
    ...(windowsSign ? { windowsSign } : {}),
    download: { checksums: electronChecksums },
    extraResource: [
      pythonRuntime,
      sitePackages,
      path.join(projectRoot, "src"),
      path.join(projectRoot, "apps"),
      path.join(projectRoot, "assets"),
      path.join(projectRoot, "scripts", "t8_download_model.py"),
      path.join(projectRoot, "scripts", "t8_environment_report.py"),
      path.join(projectRoot, "scripts", "t8_diagnostic_bundle.py"),
      path.join(projectRoot, "scripts", "t8_asr_sidecar.py"),
      path.join(projectRoot, "scripts", "t8_apply_update.py"),
      path.join(projectRoot, "manifests"),
      path.join(projectRoot, "constraints", "t8-windows.txt"),
      path.join(__dirname, ".vendor", "ffmpeg"),
      path.join(projectRoot, "T8_UPSTREAM_BASELINE.json"),
      path.join(projectRoot, "README_T8_INTEGRATION.md"),
      path.join(projectRoot, "THIRD_PARTY_NOTICES_T8.md"),
      path.join(projectRoot, "DISCLAIMER_T8.md"),
      path.join(projectRoot, "RELEASE_NOTES_v0.6.1.md"),
      path.join(projectRoot, "SECURITY_AUDIT_v0.6.1.md"),
      path.join(projectRoot, "LICENSE")
    ],
    ignore: [
      /^\/out($|\/)/,
      /^\/node_modules\/.cache($|\/)/,
      /^\/\.vendor($|\/)/,
      /^\/\.vendor-cache($|\/)/
    ],
    afterCopyExtraResources: [
      (buildPath, electronVersion, platform, arch, callback) => {
        try {
          const report = pruneRuntimeLibraries(buildPath);
          const editDependencies = pruneEditFrontendDependencies(buildPath);
          console.log(
            `[T8] Pruned ${report.removed} linker libraries (${(report.bytes / 1024 ** 3).toFixed(2)} GiB) from packaged runtime.`
          );
          if (editDependencies.removed) {
            console.log(
              `[T8] Pruned Edit frontend build dependencies (${(editDependencies.bytes / 1024 ** 2).toFixed(1)} MiB); compiled dist retained.`
            );
          }
          callback();
        } catch (error) {
          callback(error);
        }
      }
    ]
  },
  makers: [
    { name: "@electron-forge/maker-zip", platforms: ["win32"] },
    {
      name: "@electron-forge/maker-squirrel",
      config: {
        name: "T8star_Aix_dots_tts",
        authors: "T8star-Aix",
        description: "Windows dots.tts integration by T8star-Aix",
        ...(windowsSign ? { windowsSign } : {})
      }
    }
  ]
};
