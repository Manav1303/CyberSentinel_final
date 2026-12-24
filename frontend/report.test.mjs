import assert from "node:assert/strict";
import test from "node:test";
import {cases} from "./src/evalCases.ts";
import {parseReport} from "./src/report.ts";

const row = {analysis:true, validation:true, risk:true, remediation:false};
const base = {model:"gemini-3.1-flash-lite",version:1,timestamp:"2026-12-24T00:00:00Z"};
const read = data => parseReport(JSON.stringify(data));
test("baseline",()=>{
  assert.equal(read({...base,checks:Object.fromEntries(cases.map(k=>[k,row]))}).ids.length,12);
});
const partial={...base,dataset:"holdout-v1",checks:{H19:row}};
test("unscored cases excluded",()=>{
  assert.equal(read(partial).missing.length,23);
  assert.deepEqual(read(partial).ids,["H19"]);
});
test("all 24 without timestamp",()=>{
  const checks=Object.fromEntries(Array.from({length:24},(_,i)=>["H"+String(i+1).padStart(2,"0"),row]));
  assert.equal(read({...partial,timestamp:undefined,checks}).missing.length,0);
});
test("invalid or inconsistent scores",()=>{
  for(const extra of [{checks:{}},{checks:{H25:row}},{completed:24},{missing:[]},{totals:{}},
    {checks:{H19:{...row,risk:"false"}}}]) assert.throws(()=>read({...partial,...extra}));
});
