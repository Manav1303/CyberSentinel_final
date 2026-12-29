import { useRef, useState } from "react";
import { parseReport, type Report } from "./report";

const rawMessage = "This file contains model responses. Export scores with review_batch.py before importing.";
const invalidMessage = "The score file is incomplete or inconsistent. Check the dataset and prompt version.";

export function Evaluation() {
  const [report, setReport] = useState<Report>();
  const [error, setError] = useState("");
  const [missesOnly, setMissesOnly] = useState(false);
  const request = useRef(0);

  function clear() {
    request.current++;
    setReport(undefined);
    setError("");
    setMissesOnly(false);
  }

  async function load(file: File) {
    clear();
    const id = request.current;
    try {
      if (file.size > 32000) {
        setError("Choose a score-only JSON file up to 32 KB.");
        return;
      }
      const text = await file.text();
      if (request.current !== id) return;
      if (JSON.parse(text)?.cases) {
        setError(rawMessage);
        return;
      }
      setReport(parseReport(text));
    } catch {
      if (request.current === id) setError(invalidMessage);
    }
  }

  const visible = report?.ids.filter(id =>
    !missesOnly || report.columns.some(stage => !report.checks[id][stage])
  ) ?? [];

  return <section className="space-y-5">
    <header className="space-y-2">
      <p className="text-xs uppercase tracking-wider text-sky-300">Gemini 3.1 Flash-Lite &middot; Synthetic evaluation</p>
      <h2 className="text-xl font-semibold">Agent performance</h2>
      <p className="max-w-3xl text-sm text-zinc-400">
        Import a score file to see which cases passed every check. Results stay in this tab.
        Automated checks measure matches against the rubric and do not establish real-world accuracy.
      </p>
    </header>
    <div className="flex flex-wrap items-center gap-3">
      <input type="file" aria-label="Import evaluation scores" accept=".json"
        className="max-w-full text-sm file:mr-3 file:cursor-pointer file:rounded-lg file:bg-rose-600 file:px-4 file:py-3 file:text-white"
        onChange={e=>{const f=e.target.files?.[0]; if(f) void load(f); e.target.value="";}}/>
      {(report || error) && <button type="button" onClick={clear}
        className="min-h-11 rounded-lg border border-zinc-700 px-4 text-sm hover:bg-zinc-800">Clear results</button>}
    </div>
    {error && <p role="alert" className="text-rose-300">{error}</p>}
    {!report && <div className="rounded-xl border border-zinc-800 bg-[#1a1b20] p-5 text-sm leading-6 text-zinc-300">
      <h3 className="mb-2 font-semibold text-white">Preparing a score file</h3>
      <p>For a review batch, run the offline scorer from backend. For example, use this command for the first independent review.</p>
      <code className="my-3 block break-all rounded-lg bg-zinc-950 p-3 text-sky-200">
        python review_batch.py synthetic-review-holdout-v1.json --holdout --export scores.json
      </code>
      <p>Select scores.json above. Earlier baseline, paired and holdout score files work directly.</p>
    </div>}
    {report && <>
      <div className="rounded-xl border border-zinc-800 bg-[#1a1b20] p-5">
        <p className="text-xs text-zinc-400">{report.versions}</p>
        <div role="status" className="mt-3 flex flex-wrap items-baseline gap-x-5 gap-y-2">
          <h3 className="text-xl font-semibold">{report.completeCases}/{report.ids.length} cases passed every check</h3>
          <p className="text-sm text-zinc-300">{report.passed}/{report.ids.length * report.columns.length} checks passed</p>
        </div>
        <p className="mt-2 text-sm text-zinc-400">{report.ids.length} of {report.ids.length + report.missing.length} cases scored
          {report.timestamp && " | " + new Date(report.timestamp).toLocaleString()}</p>
        {report.missing.length > 0 && <p className="mt-2 text-amber-300">Unscored: {report.missing.join(", ")}</p>}
        {report.provenance && <p className="mt-2 break-words text-zinc-400">{report.provenance}</p>}
      </div>
      <div className={"grid grid-cols-2 gap-3 " + (report.columns.length === 5 ? "xl:grid-cols-5" : "xl:grid-cols-4")}>
        {report.columns.map(stage => {
          const count = report.ids.filter(id => report.checks[id][stage]).length;
          return <div key={stage} className="rounded-xl border border-zinc-800 bg-[#1a1b20] p-4">
            <h3 className="text-sm capitalize text-zinc-400">{stage}</h3>
            <p className={"mt-2 text-xl font-semibold " + (count === report.ids.length ? "text-emerald-300" : "text-amber-300")}>{count} / {report.ids.length}</p>
          </div>;
        })}
      </div>
      {report.reviews.length > 0 && <details className="rounded-lg border border-amber-500/30 p-3 text-sm text-amber-200">
        <summary className="cursor-pointer">Remediation review ({report.reviews.length})</summary>
        <ul className="mt-2 space-y-1">{report.reviews.map(reason => <li key={reason}>{reason}</li>)}</ul>
      </details>}
      {report.completeCases < report.ids.length && <label className="inline-flex min-h-11 cursor-pointer items-center gap-2 text-sm">
        <input type="checkbox" checked={missesOnly} onChange={e=>setMissesOnly(e.target.checked)}/>
        Show only cases needing review ({report.ids.length - report.completeCases})
      </label>}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">Checks by case and stage</caption>
          <thead><tr><th scope="col">Case</th>{report.columns.map(s =>
            <th scope="col" className="p-3 capitalize" key={s}>{s}</th>)}</tr></thead>
          <tbody>{visible.map(id => <tr key={id} className="border-t border-zinc-800">
            <th scope="row" className="whitespace-nowrap pr-3 font-normal">{id.replaceAll("_"," ")}</th>
            {report.columns.map(s => <td key={s} className={report.checks[id][s] ? "p-3 text-emerald-300" : "p-3 text-amber-300"}>
              {report.checks[id][s] ? "Pass" : "Review"}
            </td>)}
          </tr>)}</tbody>
        </table>
      </div>
    </>}
  </section>;
}
