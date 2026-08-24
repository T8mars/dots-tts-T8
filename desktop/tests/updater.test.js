const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { ReadableStream } = require("node:stream/web");
const {
  checkForUpdate,
  compareVersions,
  downloadUpdate,
  sha256,
  validateUpdateManifest
} = require("../src/updater");

test("compares stable semantic versions", () => {
  assert.equal(compareVersions("0.5.0", "0.4.9"), 1);
  assert.equal(compareVersions("v1.0.0-beta.1", "1.0.0"), -1);
  assert.equal(compareVersions("1.2.3", "1.2.3"), 0);
});

test("rejects update manifests for another base version", () => {
  assert.throws(
    () =>
      validateUpdateManifest(
        {
          schema_version: 1,
          version: "0.5.0",
          platform: "win32",
          arch: "x64",
          from_versions: ["0.4.0"],
          asset_name: "desktop-update-v0.5.0.zip",
          asset_size: 3,
          asset_sha256: "a".repeat(64)
        },
        "0.3.0"
      ),
    /No delta update path/
  );
});

test("discovers a digest-matched GitHub update", async () => {
  const manifest = {
    schema_version: 1,
    version: "0.5.0",
    platform: "win32",
    arch: "x64",
    from_versions: ["0.4.0"],
    asset_name: "desktop-update-v0.5.0.zip",
    asset_size: 3,
    asset_sha256: "b".repeat(64)
  };
  const responses = [
    {
      draft: false,
      prerelease: false,
      tag_name: "v0.5.0",
      html_url: "https://github.com/T8mars/comfyui-dots-tts-T8/releases/tag/v0.5.0",
      assets: [
        {
          name: "desktop-update.json",
          browser_download_url: "https://github.com/T8mars/update.json",
          size: 1
        },
        {
          name: manifest.asset_name,
          browser_download_url: `https://github.com/T8mars/${manifest.asset_name}`,
          size: 3,
          digest: `sha256:${manifest.asset_sha256}`
        }
      ]
    },
    manifest
  ];
  const fetchImpl = async () => ({ ok: true, status: 200, json: async () => responses.shift() });
  const result = await checkForUpdate({ currentVersion: "0.4.0", fetchImpl });
  assert.equal(result.available, true);
  assert.equal(result.version, "0.5.0");
});

test("rejects a release tag that disagrees with the update manifest", async () => {
  const manifest = {
    schema_version: 1,
    version: "0.5.0",
    platform: "win32",
    arch: "x64",
    from_versions: ["0.4.0"],
    asset_name: "desktop-update-v0.5.0.zip",
    asset_size: 3,
    asset_sha256: "b".repeat(64)
  };
  const responses = [
    {
      draft: false,
      prerelease: false,
      tag_name: "v0.6.0",
      html_url: "https://github.com/T8mars/comfyui-dots-tts-T8/releases/tag/v0.6.0",
      assets: [
        {
          name: "desktop-update.json",
          browser_download_url: "https://github.com/T8mars/update.json"
        }
      ]
    },
    manifest
  ];
  const fetchImpl = async () => ({ ok: true, status: 200, json: async () => responses.shift() });
  await assert.rejects(
    checkForUpdate({ currentVersion: "0.4.0", fetchImpl }),
    /release tag does not match/
  );
});

test("downloads and verifies an update payload", async (context) => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "dots-update-"));
  context.after(() => fs.rmSync(directory, { recursive: true, force: true }));
  const payload = Buffer.from("verified update");
  const source = path.join(directory, "source.zip");
  fs.writeFileSync(source, payload);
  const digest = await sha256(source);
  const stream = new ReadableStream({
    start(controller) {
      controller.enqueue(payload);
      controller.close();
    }
  });
  const fetchImpl = async () => ({ ok: true, status: 200, body: stream });
  const destination = path.join(directory, "update.zip");
  await downloadUpdate(
    {
      asset: {
        url: "https://github.com/T8mars/update.zip",
        size: payload.length,
        sha256: digest
      }
    },
    destination,
    () => {},
    fetchImpl
  );
  assert.deepEqual(fs.readFileSync(destination), payload);
});

test("resumes a partial update with an HTTP range request", async (context) => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "dots-update-resume-"));
  context.after(() => fs.rmSync(directory, { recursive: true, force: true }));
  const payload = Buffer.from("verified resumable update");
  const split = 9;
  const destination = path.join(directory, "update.zip");
  fs.writeFileSync(`${destination}.part`, payload.subarray(0, split));
  const source = path.join(directory, "source.zip");
  fs.writeFileSync(source, payload);
  const digest = await sha256(source);
  const fetchImpl = async (url, options) => {
    assert.equal(options.headers.Range, `bytes=${split}-`);
    return {
      ok: true,
      status: 206,
      body: new ReadableStream({
        start(controller) {
          controller.enqueue(payload.subarray(split));
          controller.close();
        }
      })
    };
  };
  await downloadUpdate(
    {
      asset: {
        url: "https://github.com/T8mars/update.zip",
        size: payload.length,
        sha256: digest
      }
    },
    destination,
    () => {},
    fetchImpl
  );
  assert.deepEqual(fs.readFileSync(destination), payload);
  assert.equal(fs.existsSync(`${destination}.part`), false);
});
