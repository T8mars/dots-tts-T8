const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

function sha256(file) {
  return new Promise((resolve, reject) => {
    const digest = crypto.createHash("sha256");
    const input = fs.createReadStream(file);
    input.on("error", reject);
    input.on("data", (chunk) => digest.update(chunk));
    input.on("end", () => resolve(digest.digest("hex")));
  });
}

async function validateFileHashes(files, modelDir, onFile = () => {}) {
  const issues = [];
  for (const [relative, metadata] of Object.entries(files)) {
    if (!metadata.sha256) continue;
    const local = path.join(modelDir, ...relative.split("/"));
    onFile(relative);
    const actual = await sha256(local);
    if (actual.toLowerCase() !== String(metadata.sha256).toLowerCase()) {
      issues.push({
        file: relative,
        reason: "SHA-256 不匹配",
        expected: metadata.sha256,
        actual
      });
    }
  }
  return issues;
}

module.exports = { sha256, validateFileHashes };
