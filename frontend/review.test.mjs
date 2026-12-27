import test from "node:test";
import assert from "node:assert/strict";
import { reviewChecks } from "./src/review.ts";

test("missing inputs remain visible independently", () => {
  assert.equal(reviewChecks(" ", 0, 0).length, 4);
  assert.match(reviewChecks(null, 1, 1)[0], /evidence/);
  assert.match(reviewChecks("id", 0, 1)[0], /reference/);
  assert.match(reviewChecks("id", 1, 0)[0], /remediation/);
});
test("complete input still requires staging verification", () => {
  assert.equal(reviewChecks("id", 1, 1).length, 1);
  assert.match(reviewChecks("id", 1, 1)[0], /staging/);
});
