import { cases } from "./evalCases.ts";

export const stages = ["analysis", "validation", "risk", "remediation"] as const;
const holdout = Array.from({length: 24}, (_, i) => "H" + String(i + 1).padStart(2, "0"));
type Row = Record<typeof stages[number], boolean>;
export type Report = {
  passed: number;
  versions: string;
  reviews: string[];
  timestamp?: string;
  ids: string[];
  missing: string[];
  checks: Record<string, Row>;
  provenance?: string;
};

export function parseReport(text: string): Report {
  const data = JSON.parse(text);
  const v5Set = data?.dataset === "independent-v2";
  const independent = v5Set || data?.dataset === "independent-v1";
  const fresh = independent || data?.dataset === "paired-v2";
  const paired = fresh || data?.dataset === "paired-v1";
  if (paired && (!["v2", v5Set ? "v5" : fresh ? "v4" : "v3"].includes(data.prompt_version) || data.rubric_version !== "v1")) throw Error();
  const held = data?.dataset === "holdout-v1";
  if (data?.model !== "gemini-3.1-flash-lite" ||
      (!held && ((!paired && data.dataset !== undefined && data.dataset !== "baseline-v1") || data.version !== 1 || !data.timestamp)) ||
      (data.timestamp !== undefined && (typeof data.timestamp !== "string" ||
          !Number.isFinite(Date.parse(data.timestamp)))) ||
      !data.checks || typeof data.checks !== "object" || Array.isArray(data.checks)) throw Error();
  const expected = independent ? Array.from({length:16}, (_,i) => (v5Set ? "S" : "R") + String(i+1).padStart(2,"0")) :
    held ? holdout : paired ? Array.from({length:8}, (_,i) => (fresh ? "Q0" : "P0") + (i+1)) : cases;
  const ids = expected.filter(id => Object.hasOwn(data.checks, id));
  const missing = expected.filter(id => !ids.includes(id));
  if (!ids.length || ids.length !== Object.keys(data.checks).length ||
      (!held && missing.length) || (data.completed !== undefined && data.completed !== ids.length) ||
      (data.missing !== undefined && JSON.stringify(data.missing) !== JSON.stringify(missing)) ||
      !ids.every(id => stages.every(s => typeof data.checks[id]?.[s] === "boolean"))) throw Error();
  if (data.totals !== undefined && !stages.every(s =>
      data.totals?.[s] === ids.filter(id => data.checks[id][s]).length)) throw Error();
  const version = (v: unknown) => {
    if (v === undefined) return "unknown";
    if (typeof v !== "string" || !/^v[0-9]{1,5}$/.test(v)) throw Error();
    return v;
  };
  const versions = [data.dataset ?? "Legacy baseline", "Prompt " + version(data.prompt_version),
    "Rubric " + version(data.rubric_version)].join(" | ");
  const passed = ids.reduce((sum,id) => sum + stages.filter(s => data.checks[id][s]).length, 0);
  const reviews = ids.filter(id => !data.checks[id].remediation).map(id => {
    const d = data.diagnostics?.[id];
    const reasons = [];
    if (d?.step_string === false) reasons.push("Invalid step format");
    else if (d?.keyword_match === false) reasons.push("Missing keyword");
    if (d?.references_match === false) {
      reasons.push(d.references_present === false ? "References missing" :
        d.references_valid === false ? "Invalid reference format" :
        d.references_known === false ? "Unknown document key" : "Reference mismatch");
    }
    return id + " — " + (reasons.join(", ") || "Cause unknown");
  });
  return {passed, versions, reviews, ids, missing, checks: data.checks, timestamp: data.timestamp,
    provenance: typeof data.provenance === "string" ? data.provenance.slice(0,250) : undefined};
}
