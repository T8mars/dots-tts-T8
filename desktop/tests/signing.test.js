const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { windowsSigningOptions } = require("../signing");

test("keeps ordinary developer packages unsigned", () => {
  assert.equal(windowsSigningOptions({}), null);
});

test("builds secret-free signing options from environment", (context) => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "dots-sign-"));
  context.after(() => fs.rmSync(directory, { recursive: true, force: true }));
  const certificate = path.join(directory, "publisher.pfx");
  fs.writeFileSync(certificate, "test");
  const options = windowsSigningOptions({
    WINDOWS_CERTIFICATE_FILE: certificate,
    WINDOWS_CERTIFICATE_PASSWORD: "secret"
  });
  assert.equal(options.certificateFile, certificate);
  assert.equal(options.certificatePassword, "secret");
  assert.equal(options.continueOnError, false);
});
