import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { verifyBundle } from "./verify-bundle.mjs";
import { verifyApiOrigin } from "./verify-api-origin.mjs";

test("allow local development origins and hosted HTTPS", () => {
  verifyApiOrigin("http://localhost:8000", "false");
  verifyApiOrigin("http://127.0.0.1:8000", "false");
  verifyApiOrigin("https://api.example.org", "true");
  verifyApiOrigin("https://api.example.org:8443", "true");
});

test("hosted images must not silently point at a local or malformed API", () => {
  for (const input of [undefined, "", "http://localhost:8000", "https://127.0.0.1",
    "https://[::1]", "https://test.localhost", "http://api.example.org",
    "https://api.example.org/", "https://api.example.org/api/v1",
    "https://api.example.org?private", "https://user:private@api.example.org"]) {
    assert.throws(() => verifyApiOrigin(input, "true"), error => !error.message.includes("private"));
  }
  assert.throws(() => verifyApiOrigin("https://api.example.org", "typo"));
});

function bundle(t) {
  const root = mkdtempSync(join(tmpdir(), "cs-bundle-test-"));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  mkdirSync(join(root, "assets"));
  writeFileSync(join(root, "index.html"), '<div id="root"></div><script src="/assets/main-1234Ab_c.js"></script><link href="/assets/main-1234Ab_c.css">');
  writeFileSync(join(root, "assets/main-1234Ab_c.js"), "export {}");
  writeFileSync(join(root, "assets/main-1234Ab_c.css"), "body {}");
  return root;
}

test("accept the complete entry point and reject missing or empty assets", t => {
  const root = bundle(t);
  assert.equal(verifyBundle(root), 2);
  const script = join(root, "assets/main-1234Ab_c.js");
  writeFileSync(script, "");
  assert.throws(() => verifyBundle(root), /empty asset/);
  rmSync(script);
  assert.throws(() => verifyBundle(root), /missing/);
});

for (const path of ["scores.json", ".env", "assets/source.js.map", "assets/backup.dump", "assets/extra-12345678.js"]) {
  test("reject extra file " + path, t => {
    const root = bundle(t);
    writeFileSync(join(root, path), "synthetic");
    assert.throws(() => verifyBundle(root), /Unexpected/);
  });
}
