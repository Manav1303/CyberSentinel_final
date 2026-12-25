import test from "node:test";
import assert from "node:assert/strict";
import { selectRecords } from "./src/targetView.ts";

for (const type of ["findings", "reports"]) {
  test(type + " stay scoped across selection, missing targets and reset", () => {
    const a = {target_id:"one", id:type+"-1"};
    const b = {target_id:"two", id:type+"-2"};
    const all = [a,b];
    assert.deepEqual(selectRecords(all,"one"), [a]);
    assert.deepEqual(selectRecords(all,"two"), [b]);
    assert.deepEqual(selectRecords(all,"gone"), []);
    assert.deepEqual(selectRecords([],"one"), []);
    assert.deepEqual(selectRecords(all,""), [a,b]);
  });
}
