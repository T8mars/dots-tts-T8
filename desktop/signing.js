const fs = require("node:fs");
const path = require("node:path");

function windowsSigningOptions(environment = process.env) {
  const certificate = String(environment.WINDOWS_CERTIFICATE_FILE || "").trim();
  const customParameters = String(environment.WINDOWS_SIGN_WITH_PARAMS || "").trim();
  if (!certificate && !customParameters) return null;
  const options = {
    description: "T8star-Aix dots.tts",
    website: "https://github.com/T8mars/comfyui-dots-tts-T8",
    timestampServer:
      String(environment.WINDOWS_TIMESTAMP_SERVER || "").trim() ||
      "http://timestamp.digicert.com",
    continueOnError: false,
    debug: environment.WINDOWS_SIGN_DEBUG === "1"
  };
  if (certificate) {
    const resolved = path.resolve(certificate);
    if (!fs.existsSync(resolved)) {
      throw new Error(`WINDOWS_CERTIFICATE_FILE does not exist: ${resolved}`);
    }
    options.certificateFile = resolved;
    const password = String(environment.WINDOWS_CERTIFICATE_PASSWORD || "");
    if (!password && !customParameters) {
      throw new Error(
        "WINDOWS_CERTIFICATE_PASSWORD or WINDOWS_SIGN_WITH_PARAMS is required for signing."
      );
    }
    if (password) options.certificatePassword = password;
  }
  if (customParameters) options.signWithParams = customParameters.split(/\s+/);
  return options;
}

module.exports = { windowsSigningOptions };
