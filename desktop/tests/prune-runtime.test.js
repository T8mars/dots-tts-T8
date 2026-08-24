const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");

const {
  pruneEditFrontendDependencies,
  pruneRuntimeLibraries
} = require("../scripts/prune-runtime");

test("removes build-only files while retaining the compiled Edit frontend", () => {
  const packageRoot = fs.mkdtempSync(path.join(os.tmpdir(), "dots-package-prune-"));
  const resources = path.join(packageRoot, "resources");
  const torchLib = path.join(resources, "site-packages", "torch", "lib");
  const editFrontend = path.join(resources, "apps", "edit_playground", "frontend");
  const dependencies = path.join(editFrontend, "node_modules", "demo");
  const dist = path.join(editFrontend, "dist");
  try {
    fs.mkdirSync(torchLib, { recursive: true });
    fs.mkdirSync(dependencies, { recursive: true });
    fs.mkdirSync(dist, { recursive: true });
    fs.writeFileSync(path.join(torchLib, "development.lib"), "linker");
    fs.writeFileSync(path.join(torchLib, "runtime.dll"), "runtime");
    fs.writeFileSync(path.join(dependencies, "package.js"), "build-only");
    fs.writeFileSync(path.join(dist, "index.html"), "compiled");

    assert.equal(pruneRuntimeLibraries(packageRoot).removed, 1);
    assert.equal(pruneEditFrontendDependencies(packageRoot).removed, true);
    assert.equal(fs.existsSync(path.join(torchLib, "development.lib")), false);
    assert.equal(fs.existsSync(path.join(torchLib, "runtime.dll")), true);
    assert.equal(fs.existsSync(path.join(editFrontend, "node_modules")), false);
    assert.equal(fs.readFileSync(path.join(dist, "index.html"), "utf8"), "compiled");
  } finally {
    fs.rmSync(packageRoot, { recursive: true, force: true });
  }
});
