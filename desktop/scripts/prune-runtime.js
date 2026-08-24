const fs = require("node:fs");
const path = require("node:path");

function isWithin(child, parent) {
  const relative = path.relative(parent, child);
  return relative && !relative.startsWith("..") && !path.isAbsolute(relative);
}

function pruneRuntimeLibraries(packageRoot) {
  const resolvedPackage = fs.realpathSync(packageRoot);
  const resources = path.join(resolvedPackage, "resources");
  const sitePackages = path.join(resources, "site-packages");
  if (!isWithin(sitePackages, resolvedPackage) || !fs.statSync(sitePackages).isDirectory()) {
    throw new Error(`Invalid packaged site-packages path: ${sitePackages}`);
  }

  let removed = 0;
  let bytes = 0;
  const queue = [sitePackages];
  while (queue.length) {
    const directory = queue.pop();
    for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
      const candidate = path.join(directory, entry.name);
      if (!isWithin(candidate, sitePackages) && candidate !== sitePackages) {
        throw new Error(`Refusing to inspect path outside site-packages: ${candidate}`);
      }
      if (entry.isDirectory()) {
        queue.push(candidate);
      } else if (entry.isFile() && path.extname(entry.name).toLowerCase() === ".lib") {
        const stat = fs.statSync(candidate);
        fs.unlinkSync(candidate);
        removed += 1;
        bytes += stat.size;
      }
    }
  }
  return { removed, bytes, sitePackages };
}

function directoryBytes(root) {
  let bytes = 0;
  const queue = [root];
  while (queue.length) {
    const directory = queue.pop();
    for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
      const candidate = path.join(directory, entry.name);
      if (entry.isDirectory()) queue.push(candidate);
      else if (entry.isFile()) bytes += fs.statSync(candidate).size;
    }
  }
  return bytes;
}

function pruneEditFrontendDependencies(packageRoot) {
  const resolvedPackage = fs.realpathSync(packageRoot);
  const dependencyRoot = path.join(
    resolvedPackage,
    "resources",
    "apps",
    "edit_playground",
    "frontend",
    "node_modules"
  );
  if (!fs.existsSync(dependencyRoot)) return { removed: false, bytes: 0 };
  const resolvedTarget = fs.realpathSync(dependencyRoot);
  if (!isWithin(resolvedTarget, resolvedPackage) || path.basename(resolvedTarget) !== "node_modules") {
    throw new Error(`Invalid packaged Edit dependency path: ${resolvedTarget}`);
  }
  const bytes = directoryBytes(resolvedTarget);
  fs.rmSync(resolvedTarget, { recursive: true, force: true });
  return { removed: true, bytes };
}

if (require.main === module) {
  const packageRoot = process.argv[2];
  if (!packageRoot) throw new Error("Usage: node prune-runtime.js <packaged-app-root>");
  const report = pruneRuntimeLibraries(packageRoot);
  process.stdout.write(`${JSON.stringify(report)}\n`);
}

module.exports = { pruneEditFrontendDependencies, pruneRuntimeLibraries };
