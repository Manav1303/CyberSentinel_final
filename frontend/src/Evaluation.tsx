import { useState } from "react";
import { cases } from "./evalCases";

const stages = ["analysis", "validation", "risk", "remediation"] as const;
type Report = {timestamp: string; checks: Record<string, Record<typeof stages[number], boolean>>};

export function Evaluation() {
  const [report, setReport] = useState<Report>();
  const [error, setError] = useState(false);
  async function load(file: File) {
    setReport(undefined);
    setError(false);
    try {
      if (file.size > 32000) throw Error();
      const data = JSON.parse(await file.text());
      if (data.version !== 1 || data.model !== "gemini-3.1-flash-lite" ||
          typeof data.timestamp !== "string" || !Number.isFinite(Date.parse(data.timestamp)) ||
          Object.keys(data.checks).length !== cases.length ||
          !cases.every(id => stages.every(stage => typeof data.checks[id]?.[stage] === "boolean"))) throw Error();
      setReport(data);
    } catch { setError(true); }
  }
  return <section className="space-y-5">
    <p className="text-xs uppercase tracking-wider text-sky-300">Gemini 3.1 Flash-Lite · 12 synthetic cases</p>
    <h2 className="text-xl font-semibold">Agent performance</h2>
    <p className="text-sm text-zinc-400">Import cybersentinel-scores.json from the hosted Colab run. Scores stay in this tab. These checks measure expected output matches, not overall accuracy.</p>
    <input type="file" aria-label="Import evaluation scores" accept=".json" className="max-w-full text-sm file:mr-3 file:rounded-lg file:bg-rose-600 file:px-4 file:py-2 file:text-white"
      onChange={e=>{const f=e.target.files?.[0]; if(f) void load(f); e.target.value="";}}/>
    {error && <p role="alert" className="text-rose-300">Invalid report. Select a complete 12-case score file.</p>}
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      {stages.map(stage=><div key={stage} className="rounded-xl border border-zinc-800 bg-[#1a1b20] p-5">
        <h3 className="capitalize text-zinc-400">{stage}</h3>
        <p className="mt-3 text-xl font-semibold">{report ? cases.filter(id=>report.checks[id][stage]).length+" / 12" : "Unmeasured"}</p>
      </div>)}
    </div>
    {report && <div className="overflow-x-auto">
      <p className="mb-3 text-sm">Run time · {new Date(report.timestamp).toLocaleString()}</p>
      <table className="w-full text-left text-sm"><thead><tr><th>Case</th>{stages.map(s=><th className="p-3 capitalize" key={s}>{s}</th>)}</tr></thead>
      <tbody>{cases.map(id=><tr key={id} className="border-t border-zinc-800"><th className="font-normal">{id.replaceAll("_"," ")}</th>{stages.map(s=><td key={s} className={report.checks[id][s]?"p-3 text-emerald-300":"p-3 text-amber-300"}>{report.checks[id][s]?"Pass":"Review"}</td>)}</tr>)}</tbody></table>
    </div>}
  </section>;
}
