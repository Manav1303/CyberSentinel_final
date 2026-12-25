import {readFileSync} from "node:fs";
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

test("saved holdout preserves scores and diagnostic gaps",()=>{
  const report=parseReport(readFileSync(new URL("../cloud/cybersentinel-holdout-24.json",import.meta.url),"utf8"));
  assert.equal(report.passed,93);
  assert.deepEqual(report.reviews,["H12 — Cause unknown","H19 — Reference mismatch","H24 — Reference mismatch"]);
});
test("versioned baseline and malformed metadata",()=>{
  const data={...base,dataset:"baseline-v1",prompt_version:"v3",rubric_version:"v1",
    checks:Object.fromEntries(cases.map(k=>[k,row]))};
  assert.equal(read(data).versions,"baseline-v1 | Prompt v3 | Rubric v1");
  assert.throws(()=>read({...data,prompt_version:3}));
});

test("paired reports require eight cases and matched versions",()=>{
  const data={...base,dataset:"paired-v1",rubric_version:"v1",
    checks:Object.fromEntries(Array.from({length:8},(_,i)=>["P0"+(i+1),row]))};
  for(const prompt_version of ["v2","v3"]) assert.equal(read({...data,prompt_version}).passed,24);
  assert.throws(()=>read(data));
  delete data.checks.P08;
  assert.throws(()=>read({...data,prompt_version:"v3"}));
});

test("fresh comparison rejects mixed cohorts and prompts",()=>{
  const data={...base,dataset:"paired-v2",rubric_version:"v1",
    checks:Object.fromEntries(Array.from({length:8},(_,i)=>["Q0"+(i+1),row]))};
  for(const prompt_version of ["v2","v4"]) assert.equal(read({...data,prompt_version}).passed,24);
  assert.throws(()=>read({...data,prompt_version:"v3"}));
  assert.throws(()=>read({...data,dataset:"paired-v1",prompt_version:"v2"}));
});

test("saved paired-v2 reports isolate the Q07 change",()=>{
  const load = v => parseReport(readFileSync(new URL("../cloud/paired-v2-"+v+".json",import.meta.url),"utf8"));
  const previous = load("v2"), candidate = load("v4");
  assert.deepEqual(previous.ids,candidate.ids);
  assert.equal(previous.passed,31);
  assert.deepEqual(previous.reviews,["Q07 — Reference mismatch"]);
  assert.equal(candidate.passed,32);
  assert.deepEqual(candidate.reviews,[]);
  for (const id of previous.ids) {
    assert.deepEqual(candidate.checks[id],{...previous.checks[id], remediation:true});
  }
});

test("independent reports require all 16 R cases and the correct prompt",()=>{
  const data={...base,dataset:"independent-v1",rubric_version:"v1",prompt_version:"v4",
    checks:Object.fromEntries(Array.from({length:16},(_,i)=>["R"+String(i+1).padStart(2,"0"),row]))};
  assert.equal(read(data).passed,48);
  assert.throws(()=>read({...data,prompt_version:"v3"}));
  assert.throws(()=>read({...data,dataset:"paired-v2"}));
  delete data.checks.R16;
  assert.throws(()=>read(data));
});

test("independent cloud results preserve the V4 regression",()=>{
  const load = v => parseReport(readFileSync(new URL("../cloud/independent-v1-"+v+".json",import.meta.url),"utf8"));
  const a=load("v2"), b=load("v4");
  assert.deepEqual([a.passed,b.passed],[62,58]);
  for (const [report,misses] of [[a,["R07","R12"]],[b,["R04","R05","R08","R10","R13","R15"]]]) {
    assert.deepEqual(report.reviews,misses.map(id=>id+" — Reference mismatch"));
    for(const id of report.ids) assert.deepEqual(report.checks[id],{
      analysis:true, validation:true, risk:true, remediation:!misses.includes(id)
    });
  }
});

test("S cohort is isolated from the earlier independent run",()=>{
  const data={...base,dataset:"independent-v2",rubric_version:"v1",prompt_version:"v5",
    checks:Object.fromEntries(Array.from({length:16},(_,i)=>["S"+String(i+1).padStart(2,"0"),row]))};
  assert.equal(read(data).passed,48);
  assert.equal(read({...data,prompt_version:"v2"}).passed,48);
  assert.throws(()=>read({...data,prompt_version:"v4"}));
  assert.throws(()=>read({...data,dataset:"independent-v1",prompt_version:"v2"}));
});

test("T cases require V2 or V6 and independent-v3",()=>{
  const data={...base,dataset:"independent-v3",rubric_version:"v1",prompt_version:"v6",
    checks:Object.fromEntries(Array.from({length:16},(_,i)=>["T"+String(i+1).padStart(2,"0"),row]))};
  assert.equal(read(data).passed,48);
  assert.equal(read({...data,prompt_version:"v2"}).passed,48);
  assert.throws(()=>read({...data,prompt_version:"v5"}));
  assert.throws(()=>read({...data,dataset:"independent-v2",prompt_version:"v2"}));
});
