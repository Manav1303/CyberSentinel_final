import { cases } from "./evalCases.ts";

export const stages = ["analysis", "validation", "risk", "remediation"] as const;
const holdout = Array.from({length: 24}, (_, i) => "H" + String(i + 1).padStart(2, "0"));
const reviewStages = ["retrieval", ...stages] as const;
type Row = Record<typeof stages[number], boolean> & { retrieval?: boolean };
export type Report = {
  dataset?: string;
  rubric?: string;
  columns: readonly (keyof Row)[];
  completeCases: number;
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
  const reviewSets = new Map([
    ["review-original", {ids: cases, prompts: ["unversioned", "review-v2"]}],
    ["review-holdout", {ids: numbered("fresh_"), prompts: ["review-v2"]}],
    ["review-independent", {ids: numbered("independent_"), prompts: ["review-v3"]}],
  ]);
  const review = reviewSets.get(data?.dataset);
  const columns = review ? reviewStages : stages;
  if (!review && data?.checks && Object.values(data.checks).some(row =>
      row !== null && typeof row === "object" && Object.hasOwn(row, "retrieval"))) throw Error();
  if (review && (!review.prompts.includes(data.prompt_version) || data.rubric_version !== "v1" ||
      !exactKeys(data, ["version","dataset","model","timestamp","prompt_version","rubric_version","checks","diagnostics"]) ||
      !exactKeys(data.diagnostics, review.ids))) throw Error();
  const cohorts = new Map([
    ["paired-v1", ["P","v3"]], ["paired-v2", ["Q","v4"]],
    ["independent-v1", ["R","v4"]], ["independent-v2", ["S","v5"]],
    ["independent-v3", ["T","v6"]],
  ]);
  const paired = cohorts.get(data?.dataset);
  if (paired && (!["v2", paired[1]].includes(data.prompt_version) || data.rubric_version !== "v1")) throw Error();
  const held = data?.dataset === "holdout-v1";
  if (data?.model !== "gemini-3.1-flash-lite" ||
      (!held && ((!review && !paired && data.dataset !== undefined && data.dataset !== "baseline-v1") || data.version !== 1 || !data.timestamp)) ||
      (data.timestamp !== undefined && (typeof data.timestamp !== "string" ||
          !Number.isFinite(Date.parse(data.timestamp)))) ||
      !data.checks || typeof data.checks !== "object" || Array.isArray(data.checks)) throw Error();
  const expected = review ? review.ids : held ? holdout : paired ? Array.from(
    {length: data.dataset.startsWith("independent-") ? 16 : 8},
    (_,i) => paired[0] + String(i+1).padStart(2,"0")) : cases;
  const ids = expected.filter(id => Object.hasOwn(data.checks, id));
  const missing = expected.filter(id => !ids.includes(id));
  if (!ids.length || ids.length !== Object.keys(data.checks).length ||
      (!held && missing.length) || (data.completed !== undefined && data.completed !== ids.length) ||
      (data.missing !== undefined && JSON.stringify(data.missing) !== JSON.stringify(missing)) ||
      !ids.every(id => columns.every(s => typeof data.checks[id]?.[s] === "boolean"))) throw Error();
  if (review) {
    for (const id of ids) {
      const flags = data.diagnostics[id];
      const keys = ["step_string", "keyword_match", "references_match"];
      if (!exactKeys(data.checks[id], columns) || !exactKeys(flags, keys) ||
          keys.some(key => typeof flags[key] !== "boolean") ||
          data.checks[id].remediation !== keys.every(key => flags[key])) throw Error();
    }
  }
  if (data.totals !== undefined && !columns.every(s =>
      data.totals?.[s] === ids.filter(id => data.checks[id][s]).length)) throw Error();
  const version = (v: unknown) => {
    if (v === undefined) return "unknown";
    if (typeof v !== "string" || !/^v[0-9]{1,5}$/.test(v)) throw Error();
    return v;
  };
  const versions = [data.dataset ?? "Legacy baseline", "Prompt " + (review ? data.prompt_version : version(data.prompt_version)),
    "Rubric " + version(data.rubric_version)].join(" | ");
  const passed = ids.reduce((sum,id) => sum + columns.filter(s => data.checks[id][s]).length, 0);
  const completeCases = ids.filter(id => columns.every(s => data.checks[id][s])).length;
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
  return {dataset:data.dataset, rubric:data.rubric_version,
    columns, completeCases, passed, versions, reviews, ids, missing, checks: data.checks, timestamp: data.timestamp,
    provenance: typeof data.provenance === "string" ? data.provenance.slice(0,250) : undefined};
}

export function compareReports(baseline: Report, current: Report) {
  if (!baseline.dataset || baseline.dataset !== current.dataset ||
      !baseline.rubric || baseline.rubric !== current.rubric ||
      baseline.missing.length || current.missing.length ||
      baseline.ids.length !== current.ids.length ||
      baseline.ids.some((id, i) => id !== current.ids[i]) ||
      baseline.columns.join() !== current.columns.join()) {
    throw new Error("Choose two complete reports with the same dataset and rubric.");
  }
  const changes = current.columns.map(stage => ({
    stage,
    gained: current.ids.filter(id => !baseline.checks[id][stage] && current.checks[id][stage]),
    lost: current.ids.filter(id => baseline.checks[id][stage] && !current.checks[id][stage]),
  }));
  return {
    caseDelta: current.completeCases - baseline.completeCases,
    checkDelta: current.passed - baseline.passed,
    changes: changes.filter(c => c.gained.length || c.lost.length),
  };
}

function numbered(prefix: string) {
  return Array.from({length: 12}, (_, i) => prefix + String(i + 1).padStart(2, "0"));
}

function exactKeys(value: unknown, keys: readonly string[]) {
  return value !== null && typeof value === "object" && !Array.isArray(value) &&
    Object.keys(value).length === keys.length && keys.every(key => Object.hasOwn(value, key));
}
