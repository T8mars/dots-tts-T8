const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { Readable, Transform } = require("node:stream");
const { pipeline } = require("node:stream/promises");

const DEFAULT_RELEASE_API =
  "https://api.github.com/repos/T8mars/dots-tts-T8/releases/latest";
const TRUSTED_DOWNLOAD_HOSTS = new Set([
  "github.com",
  "api.github.com",
  "objects.githubusercontent.com",
  "release-assets.githubusercontent.com"
]);

function parseVersion(value) {
  const match = String(value || "")
    .trim()
    .replace(/^v/i, "")
    .match(/^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$/);
  if (!match) throw new Error(`Invalid semantic version: ${value}`);
  return {
    major: Number(match[1]),
    minor: Number(match[2]),
    patch: Number(match[3]),
    prerelease: match[4] || ""
  };
}

function compareVersions(left, right) {
  const a = parseVersion(left);
  const b = parseVersion(right);
  for (const key of ["major", "minor", "patch"]) {
    if (a[key] !== b[key]) return a[key] < b[key] ? -1 : 1;
  }
  if (a.prerelease === b.prerelease) return 0;
  if (!a.prerelease) return 1;
  if (!b.prerelease) return -1;
  return a.prerelease.localeCompare(b.prerelease);
}

function trustedHttpsUrl(value) {
  const url = new URL(value);
  if (url.protocol !== "https:" || !TRUSTED_DOWNLOAD_HOSTS.has(url.hostname)) {
    throw new Error(`Untrusted update URL: ${url.origin}`);
  }
  return url.toString();
}

function validateUpdateManifest(manifest, currentVersion) {
  if (!manifest || Number(manifest.schema_version) !== 1) {
    throw new Error("Unsupported desktop update manifest schema.");
  }
  parseVersion(manifest.version);
  parseVersion(currentVersion);
  if (manifest.platform !== "win32" || manifest.arch !== "x64") {
    throw new Error("The update does not target Windows x64.");
  }
  if (!/^[0-9a-f]{64}$/i.test(String(manifest.asset_sha256 || ""))) {
    throw new Error("The update manifest has no valid SHA-256.");
  }
  if (!String(manifest.asset_name || "").endsWith(".zip")) {
    throw new Error("The update asset must be a ZIP patch.");
  }
  const size = Number(manifest.asset_size);
  if (!Number.isSafeInteger(size) || size <= 0 || size > 10 * 1024 ** 3) {
    throw new Error("The update asset size is invalid.");
  }
  const supported = Array.isArray(manifest.from_versions)
    ? manifest.from_versions.map(String)
    : [];
  if (supported.length && !supported.includes(String(currentVersion))) {
    throw new Error(`No delta update path from ${currentVersion} to ${manifest.version}.`);
  }
  return {
    ...manifest,
    asset_size: size,
    asset_sha256: String(manifest.asset_sha256).toLowerCase()
  };
}

async function fetchJson(url, fetchImpl) {
  const response = await fetchImpl(trustedHttpsUrl(url), {
    headers: {
      Accept: "application/vnd.github+json",
      "User-Agent": "T8star-Aix-dots-tts-updater"
    },
    signal: AbortSignal.timeout(30_000)
  });
  if (!response.ok) throw new Error(`Update request failed: HTTP ${response.status}`);
  return response.json();
}

async function checkForUpdate({
  currentVersion,
  apiUrl = DEFAULT_RELEASE_API,
  fetchImpl = fetch
}) {
  const release = await fetchJson(apiUrl, fetchImpl);
  if (release.draft || release.prerelease) {
    return { available: false, currentVersion, reason: "latest-release-not-stable" };
  }
  const assets = Array.isArray(release.assets) ? release.assets : [];
  const manifestAsset = assets.find((asset) => asset.name === "desktop-update.json");
  if (!manifestAsset) {
    return { available: false, currentVersion, reason: "no-desktop-update" };
  }
  const manifest = validateUpdateManifest(
    await fetchJson(manifestAsset.browser_download_url, fetchImpl),
    currentVersion
  );
  if (compareVersions(String(release.tag_name || ""), manifest.version) !== 0) {
    throw new Error("GitHub release tag does not match the update manifest version.");
  }
  if (compareVersions(manifest.version, currentVersion) <= 0) {
    return { available: false, currentVersion, version: manifest.version, reason: "current" };
  }
  const bundle = assets.find((asset) => asset.name === manifest.asset_name);
  if (!bundle) throw new Error(`Release asset is missing: ${manifest.asset_name}`);
  if (Number(bundle.size) !== manifest.asset_size) {
    throw new Error("GitHub asset size does not match the update manifest.");
  }
  const githubDigest = String(bundle.digest || "").replace(/^sha256:/i, "").toLowerCase();
  if (githubDigest && githubDigest !== manifest.asset_sha256) {
    throw new Error("GitHub asset digest does not match the update manifest.");
  }
  return {
    available: true,
    currentVersion,
    version: manifest.version,
    notes: String(manifest.notes || release.body || ""),
    releaseUrl: trustedHttpsUrl(release.html_url),
    asset: {
      name: manifest.asset_name,
      size: manifest.asset_size,
      sha256: manifest.asset_sha256,
      url: trustedHttpsUrl(bundle.browser_download_url)
    },
    manifest
  };
}

function sha256(file) {
  return new Promise((resolve, reject) => {
    const hash = crypto.createHash("sha256");
    const stream = fs.createReadStream(file);
    stream.on("error", reject);
    stream.on("data", (chunk) => hash.update(chunk));
    stream.on("end", () => resolve(hash.digest("hex")));
  });
}

async function downloadUpdate(update, destination, onProgress = () => {}, fetchImpl = fetch) {
  if (!update?.asset) throw new Error("No downloadable update is selected.");
  const assetUrl = trustedHttpsUrl(update.asset.url);
  const target = path.resolve(destination);
  const partial = `${target}.part`;
  fs.mkdirSync(path.dirname(target), { recursive: true });
  let offset = fs.existsSync(partial) ? fs.statSync(partial).size : 0;
  if (offset > update.asset.size) {
    fs.rmSync(partial, { force: true });
    offset = 0;
  }
  const headers = {
    Accept: "application/octet-stream",
    "User-Agent": "T8star-Aix-dots-tts-updater"
  };
  if (offset) headers.Range = `bytes=${offset}-`;
  const response = await fetchImpl(assetUrl, {
    headers,
    signal: AbortSignal.timeout(30 * 60_000)
  });
  if (!response.ok) throw new Error(`Update download failed: HTTP ${response.status}`);
  if (offset && response.status !== 206) {
    fs.rmSync(partial, { force: true });
    offset = 0;
  }
  let received = offset;
  const progress = new Transform({
    transform(chunk, encoding, callback) {
      received += chunk.length;
      onProgress({ received, total: update.asset.size });
      callback(null, chunk);
    }
  });
  await pipeline(
    Readable.fromWeb(response.body),
    progress,
    fs.createWriteStream(partial, { flags: offset ? "a" : "w" })
  );
  if (received !== update.asset.size) {
    throw new Error(`Update download is incomplete: ${received}/${update.asset.size}`);
  }
  const digest = await sha256(partial);
  if (digest !== update.asset.sha256) {
    fs.rmSync(partial, { force: true });
    throw new Error("Downloaded update SHA-256 does not match the release metadata.");
  }
  fs.renameSync(partial, target);
  return target;
}

module.exports = {
  DEFAULT_RELEASE_API,
  checkForUpdate,
  compareVersions,
  downloadUpdate,
  parseVersion,
  sha256,
  trustedHttpsUrl,
  validateUpdateManifest
};
