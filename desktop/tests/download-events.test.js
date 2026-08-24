const test = require("node:test");
const assert = require("node:assert/strict");
const { JsonLineParser } = require("../src/download-events");

test("parses JSON events split across arbitrary stdout chunks", () => {
  const parser = new JsonLineParser();
  assert.deepEqual(parser.push('{"event":"ret'), []);
  assert.deepEqual(parser.push('ry","attempt":1}\n{"event":"rea'), [
    { event: "retry", attempt: 1 }
  ]);
  assert.deepEqual(parser.push('dy","path":"D:/models"}\n'), [
    { event: "ready", path: "D:/models" }
  ]);
  assert.deepEqual(parser.flush(), []);
});

test("ignores non-JSON progress lines without losing later events", () => {
  const parser = new JsonLineParser();
  assert.deepEqual(parser.push('Fetching files 20%\n{"event":"start"}\n'), [
    { event: "start" }
  ]);
});
