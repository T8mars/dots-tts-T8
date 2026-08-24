const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { sha256, validateFileHashes } = require("../src/model-validation");

test("validates pinned model file hashes", async (context) => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "dots-tts-t8-hash-"));
  context.after(() => fs.rmSync(directory, { recursive: true, force: true }));
  const file = path.join(directory, "config.json");
  fs.writeFileSync(file, "{}", "utf8");
  const expected = await sha256(file);

  assert.deepEqual(
    await validateFileHashes({ "config.json": { sha256: expected } }, directory),
    []
  );
  const issues = await validateFileHashes(
    { "config.json": { sha256: "0".repeat(64) } },
    directory
  );
  assert.equal(issues[0].reason, "SHA-256 不匹配");
});
