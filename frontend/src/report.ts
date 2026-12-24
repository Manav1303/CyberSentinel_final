import { cases } from "./evalCases.ts";

export const stages = ["analysis", "validation", "risk", "remediation"] as const;
const holdout = Array.from({length: 24}, (_, i) => "H" + String(i + 1).padStart(2, "0"));
type Row = Record<typeof stages[number], boolean>;
export type Report = {
  timestamp?: string;
  ids: string[];
  missing: string[];
  checks: Record<string, Row>;
  provenance?: string;
};

export function parseReport(text: string): Report {
  const data = JSON.parse(text);
  const held = data?.dataset === "holdout-v1";
  if (data?.model !== "gemini-3.1-flash-lite" ||
      (!held && (data.dataset !== undefined || data.version !== 1 || !data.timestamp)) ||
      (data.timestamp !== undefined && (typeof data.timestamp !== "string" ||
          !Number.isFinite(Date.parse(data.timestamp)))) ||
      !data.checks || typeof data.checks !== "object" || Array.isArray(data.checks)) throw Error();
  const expected = held ? holdout : cases;
  const ids = expected.filter(id => Object.hasOwn(data.checks, id));
  const missing = expected.filter(id => !ids.includes(id));
  if (!ids.length || ids.length !== Object.keys(data.checks).length ||
      (!held && missing.length) || (data.completed !== undefined && data.completed !== ids.length) ||
      (data.missing !== undefined && JSON.stringify(data.missing) !== JSON.stringify(missing)) ||
      !ids.every(id => stages.every(s => typeof data.checks[id]?.[s] === "boolean"))) throw Error();
  if (data.totals !== undefined && !stages.every(s =>
      data.totals?.[s] === ids.filter(id => data.checks[id][s]).length)) throw Error();
  return {ids, missing, checks: data.checks, timestamp: data.timestamp,
    provenance: typeof data.provenance === "string" ? data.provenance.slice(0,250) : undefined};
}
