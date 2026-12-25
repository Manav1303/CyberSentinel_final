import { useState } from "react";
import { parseReport, stages, type Report } from "./report";

export function Evaluation() {
  const [report, setReport] = useState<Report>();
  const [error, setError] = useState(false);
  async function load(file: File) {
    setReport(undefined);
    setError(false);
    try {
      if (file.size > 32000) throw Error();
      setReport(parseReport(await file.text()));
    } catch { setError(true); }
  }
  return <section className="space-y-5">
    <p className="text-xs uppercase tracking-wider text-sky-300">Gemini 3.1 Flash-Lite · Synthetic evaluation</p>
    <h2 className="text-xl font-semibold">Agent performance</h2>
    <p className="text-sm text-zinc-400">Import a baseline, paired, independent or holdout JSON file from the hosted Colab run. Scores stay in this tab. These checks measure expected output matches, not overall accuracy.</p>
    <input type="file" aria-label="Import evaluation scores" accept=".json" className="max-w-full text-sm file:mr-3 file:rounded-lg file:bg-rose-600 file:px-4 file:py-2 file:text-white"
      onChange={e=>{const f=e.target.files?.[0]; if(f) void load(f); e.target.value="";}}/>
    {error && <p role="alert" className="text-rose-300">Invalid report. Select a valid baseline, paired, independent or holdout score file.</p>}
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      {stages.map(stage=><div key={stage} className="rounded-xl border border-zinc-800 bg-[#1a1b20] p-5">
        <h3 className="capitalize text-zinc-400">{stage}</h3>
        <p className="mt-3 text-xl font-semibold">{report ? report.ids.filter(id=>report.checks[id][stage]).length+" / "+report.ids.length : "Unmeasured"}</p>
      </div>)}
    </div>
    {report && <div className="overflow-x-auto">
      <p>{report.passed}/{report.ids.length * stages.length} checks passed</p>
      <p className="mb-3 text-sm text-zinc-400">{report.versions}</p>
      {report.reviews.length > 0 && <div className="mb-3 text-amber-300">
        <h3>Remediation review</h3>
        <ul>{report.reviews.map(reason => <li key={reason}>{reason}</li>)}</ul>
      </div>}
      <p className="mb-3 text-sm">{report.ids.length} of {report.ids.length + report.missing.length} cases scored
        {report.timestamp && " | " + new Date(report.timestamp).toLocaleString()}</p>
      {report.missing.length > 0 && <p className="mb-3 text-amber-300">Unscored: {report.missing.join(", ")}</p>}
      {report.provenance && <p className="mb-3 text-zinc-400">{report.provenance}</p>}
      <table className="w-full text-left text-sm"><thead><tr><th>Case</th>{stages.map(s=><th className="p-3 capitalize" key={s}>{s}</th>)}</tr></thead>
      <tbody>{report.ids.map(id=><tr key={id} className="border-t border-zinc-800"><th className="font-normal">{id.replaceAll("_"," ")}</th>{stages.map(s=><td key={s} className={report.checks[id][s]?"p-3 text-emerald-300":"p-3 text-amber-300"}>{report.checks[id][s]?"Pass":"Review"}</td>)}</tr>)}</tbody></table>
    </div>}
  </section>;
}
