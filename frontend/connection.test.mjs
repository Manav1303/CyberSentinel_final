import test from "node:test";
import assert from "node:assert/strict";
import { accessFailure, connectionLabel } from "./src/connection.ts";

test("signed-out and rejected tokens keep a successful health result", () => {
  assert.equal(accessFailure(401, false), "signed-out");
  assert.equal(accessFailure(401, true), "invalid");
  assert.equal(connectionLabel(true, false, false), "API & DB Online");
});

test("permission and data failures stay separate from authentication", () => {
  assert.equal(accessFailure(403, true), "denied");
  assert.equal(accessFailure(500, false), "failed");
  assert.equal(accessFailure(undefined, true), "failed");
});

test("checking, API outage and database outage use different labels", () => {
  assert.equal(connectionLabel(false, true, false), "Checking connection");
  assert.equal(connectionLabel(false, false, false), "API unavailable");
  assert.equal(connectionLabel(false, false, true), "Database unavailable");
});
