import { FormEvent, useCallback, useEffect, useState } from "react";
import {
  API_BASE_URL,
  AgentRunItem,
  AuditLogItem,
  DisclosureItem,
  DomainObservationItem,
  FindingItem,
  HealthResponse,
  ReportItem,
  ScanJobItem,
  ScannerInfo,
  TargetItem,
  apiRequest,
} from "./api";

type TabId =
  | "overview"
  | "targets"
  | "discovery"
  | "scans"
  | "reports"
  | "audit";

const STATUS_BADGE: Record<string, string> = {
  authorized: "border-emerald-800 bg-emerald-950/60 text-emerald-300",
  completed: "border-emerald-800 bg-emerald-950/60 text-emerald-300",
  allow: "border-emerald-800 bg-emerald-950/60 text-emerald-300",
  approved: "border-sky-800 bg-sky-950/60 text-sky-300",
  sent: "border-indigo-800 bg-indigo-950/60 text-indigo-300",
  passive_only: "border-slate-700 bg-slate-800 text-slate-300",
  draft: "border-amber-800 bg-amber-950/60 text-amber-300",
  queued: "border-amber-800 bg-amber-950/60 text-amber-300",
  revoked: "border-rose-800 bg-rose-950/60 text-rose-300",
  expired: "border-rose-800 bg-rose-950/60 text-rose-300",
  blocked: "border-rose-800 bg-rose-950/60 text-rose-300",
  failed: "border-rose-800 bg-rose-950/60 text-rose-300",
  deny: "border-rose-800 bg-rose-950/60 text-rose-300",
  critical: "border-rose-700 bg-rose-950 text-rose-200",
  high: "border-orange-700 bg-orange-950/60 text-orange-300",
  medium: "border-amber-700 bg-amber-950/60 text-amber-300",
  low: "border-sky-800 bg-sky-950/60 text-sky-300",
};

function Badge({ value }: { value: string }) {
  const cls = STATUS_BADGE[value] ?? "border-slate-700 bg-slate-800 text-slate-300";
  return (
    <span className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-medium ${cls}`}>
      {value}
    </span>
  );
}

export default function App() {
  const [tab, setTab] = useState<TabId>("overview");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [targets, setTargets] = useState<TargetItem[]>([]);
  const [scanners, setScanners] = useState<ScannerInfo[]>([]);
  const [scans, setScans] = useState<ScanJobItem[]>([]);
  const [findings, setFindings] = useState<FindingItem[]>([]);
  const [observations, setObservations] = useState<DomainObservationItem[]>([]);
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [disclosures, setDisclosures] = useState<DisclosureItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [agentRuns, setAgentRuns] = useState<AgentRunItem[]>([]);

  // Target registration form
  const [newUrl, setNewUrl] = useState("http://localhost:3000");
  const [newOwner, setNewOwner] = useState("Lab Owner");
  const [newOrg, setNewOrg] = useState("CyberSentinel Lab");
  const [newMode, setNewMode] = useState<"lab" | "authorized">("lab");

  // Discovery observation form
  const [obsDomain, setObsDomain] = useState("");
  const [obsSource, setObsSource] = useState("manual-passive");

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [h, t, sc, sj, f, obs, rep, disc, logs, runs] = await Promise.all([
        apiRequest<HealthResponse>("/api/v1/health"),
        apiRequest<TargetItem[]>("/api/v1/targets"),
        apiRequest<ScannerInfo[]>("/api/v1/scanners"),
        apiRequest<ScanJobItem[]>("/api/v1/scans"),
        apiRequest<FindingItem[]>("/api/v1/findings"),
        apiRequest<DomainObservationItem[]>("/api/v1/discovery/observations"),
        apiRequest<ReportItem[]>("/api/v1/reports"),
        apiRequest<DisclosureItem[]>("/api/v1/disclosures"),
        apiRequest<AuditLogItem[]>("/api/v1/audit-logs"),
        apiRequest<AgentRunItem[]>("/api/v1/agents/runs"),
      ]);
      setHealth(h);
      setTargets(t);
      setScanners(sc);
      setScans(sj);
      setFindings(f);
      setObservations(obs);
      setReports(rep);
      setDisclosures(disc);
      setAuditLogs(logs);
      setAgentRuns(runs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load data from backend.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleCreateTarget = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await apiRequest<TargetItem>("/api/v1/targets", {
        method: "POST",
        body: JSON.stringify({
          url: newUrl,
          owner_name: newOwner,
          organization_name: newOrg,
          mode: newMode,
        }),
      });
      setNotice("Target registered as passive_only. Grant authorization before active testing.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create target.");
    }
  };

  const handleCreateObservation = async (e: FormEvent) => {
    e.preventDefault();
    if (!obsDomain.trim()) return;
    setError(null);
    setNotice(null);
    try {
      await apiRequest<DomainObservationItem>("/api/v1/discovery/observations", {
        method: "POST",
        body: JSON.stringify({
          domain: obsDomain.trim(),
          source_name: obsSource.trim() || "manual-passive",
        }),
      });
      setObsDomain("");
      setNotice("Passive observation recorded (no scan triggered).");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not record observation.");
    }
  };

  const handleGenerateReport = async (targetId: string) => {
    setError(null);
    setNotice(null);
    try {
      await apiRequest<ReportItem>("/api/v1/reports", {
        method: "POST",
        body: JSON.stringify({ target_id: targetId, report_type: "executive" }),
      });
      setNotice("PDF report generated.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not generate report.");
    }
  };

  const handleApproveDisclosure = async (id: string) => {
    setError(null);
    try {
      await apiRequest<DisclosureItem>(`/api/v1/disclosures/${id}/approve`, {
        method: "POST",
        body: JSON.stringify({ approved_by: "dashboard-reviewer" }),
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not approve disclosure.");
    }
  };

  const handleSendDisclosure = async (id: string) => {
    setError(null);
    try {
      await apiRequest<DisclosureItem>(`/api/v1/disclosures/${id}/send`, {
        method: "POST",
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not send disclosure.");
    }
  };

  const handleAcknowledgeDisclosure = async (id: string) => {
    setError(null);
    try {
      await apiRequest<DisclosureItem>(`/api/v1/disclosures/${id}/acknowledge`, {
        method: "POST",
      });
      await loadAll();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not acknowledge disclosure.",
      );
    }
  };

  const tabs: { id: TabId; label: string }[] = [
    { id: "overview", label: "Overview" },
    { id: "targets", label: `Targets (${targets.length})` },
    { id: "discovery", label: `Discovery (${observations.length})` },
    { id: "scans", label: `Scans & Findings (${findings.length})` },
    { id: "reports", label: `Reports & Disclosures (${reports.length})` },
    { id: "audit", label: `Audit & Agents (${auditLogs.length})` },
  ];

  const isHealthy = health?.status === "ok" && health?.database === "connected";

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/80">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-white">
              CyberSentinel
            </h1>
            <p className="text-xs text-slate-400">
              AI-Powered Security Intelligence &amp; Authorized Assessment Platform
            </p>
          </div>
          <div className="flex items-center gap-3">
            <Badge value={isHealthy ? "authorized" : "failed"} />
            <span className="text-xs text-slate-400">
              {isHealthy ? `API & DB connected (v${health?.version})` : "API degraded"}
            </span>
            <button
              type="button"
              onClick={() => void loadAll()}
              disabled={loading}
              className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700 disabled:opacity-50"
            >
              {loading ? "Refreshing..." : "Refresh"}
            </button>
          </div>
        </div>
        <nav
          aria-label="Dashboard sections"
          className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-6 pb-2"
        >
          {tabs.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className={`whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                tab === t.id
                  ? "bg-sky-600 text-white"
                  : "text-slate-400 hover:bg-slate-800 hover:text-slate-200"
              }`}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-6 py-6">
        <div className="rounded-lg border border-slate-800 bg-slate-900/50 px-4 py-2.5 text-xs text-slate-300">
          <strong className="text-sky-300">Security Invariant:</strong> Passive discovery never
          authorizes active testing. All active scans require valid server-side authorization and
          scope verification. Disclosures remain draft-only until explicit human approval.
        </div>

        {error && (
          <div className="rounded-lg border border-rose-900/70 bg-rose-950/50 px-4 py-3 text-sm text-rose-200">
            {error}
          </div>
        )}
        {notice && (
          <div className="rounded-lg border border-emerald-900/70 bg-emerald-950/40 px-4 py-3 text-sm text-emerald-200">
            {notice}
          </div>
        )}

        {tab === "overview" && (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="Targets Registered" value={targets.length} />
            <StatCard label="Passive Observations" value={observations.length} />
            <StatCard label="Scan Jobs" value={scans.length} />
            <StatCard label="Findings" value={findings.length} />
            <StatCard label="PDF Reports" value={reports.length} />
            <StatCard label="Disclosures" value={disclosures.length} />
            <StatCard label="Agent Runs" value={agentRuns.length} />
            <StatCard label="Audit Events" value={auditLogs.length} />
          </div>
        )}

        {tab === "targets" && (
          <div className="space-y-6">
            <form
              onSubmit={(e) => void handleCreateTarget(e)}
              className="grid gap-3 rounded-xl border border-slate-800 bg-slate-900/60 p-5 sm:grid-cols-5"
            >
              <input
                value={newUrl}
                onChange={(e) => setNewUrl(e.target.value)}
                placeholder="http://localhost:3000"
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 sm:col-span-2"
                required
              />
              <input
                value={newOwner}
                onChange={(e) => setNewOwner(e.target.value)}
                placeholder="Owner"
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                required
              />
              <select
                value={newMode}
                onChange={(e) => setNewMode(e.target.value as "lab" | "authorized")}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
              >
                <option value="lab">Lab Mode</option>
                <option value="authorized">Authorized Mode</option>
              </select>
              <button
                type="submit"
                className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-medium text-white hover:bg-sky-500"
              >
                Register Target
              </button>
              <input
                value={newOrg}
                onChange={(e) => setNewOrg(e.target.value)}
                placeholder="Organization"
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 sm:col-span-2"
                required
              />
            </form>

            <section className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Canonical URL</th>
                    <th className="px-4 py-3">Mode</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Owner</th>
                    <th className="px-4 py-3">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {targets.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-6 text-center text-slate-400">
                        No targets registered yet.
                      </td>
                    </tr>
                  ) : (
                    targets.map((t) => (
                      <tr key={t.id}>
                        <td className="px-4 py-3 font-mono text-xs text-slate-200">
                          {t.canonical_url}
                        </td>
                        <td className="px-4 py-3">
                          <Badge value={t.mode} />
                        </td>
                        <td className="px-4 py-3">
                          <Badge value={t.status} />
                        </td>
                        <td className="px-4 py-3 text-slate-300">{t.owner_name}</td>
                        <td className="px-4 py-3">
                          <button
                            type="button"
                            onClick={() => void handleGenerateReport(t.id)}
                            className="rounded border border-slate-700 px-2.5 py-1 text-xs text-slate-200 hover:bg-slate-800"
                          >
                            Generate PDF
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </section>
          </div>
        )}

        {tab === "discovery" && (
          <div className="space-y-6">
            <form
              onSubmit={(e) => void handleCreateObservation(e)}
              className="flex flex-wrap gap-3 rounded-xl border border-slate-800 bg-slate-900/60 p-5"
            >
              <input
                value={obsDomain}
                onChange={(e) => setObsDomain(e.target.value)}
                placeholder="example.com (passive only)"
                className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                required
              />
              <input
                value={obsSource}
                onChange={(e) => setObsSource(e.target.value)}
                placeholder="Source (e.g. ct-logs, rdap)"
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
              />
              <button
                type="submit"
                className="rounded-lg bg-slate-700 px-4 py-2 text-sm font-medium text-white hover:bg-slate-600"
              >
                Add Passive Observation
              </button>
            </form>

            <section className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Domain</th>
                    <th className="px-4 py-3">Source</th>
                    <th className="px-4 py-3">Registered</th>
                    <th className="px-4 py-3">First Seen</th>
                    <th className="px-4 py-3">Launch Estimate</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {observations.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-6 text-center text-slate-400">
                        No passive observations recorded yet.
                      </td>
                    </tr>
                  ) : (
                    observations.map((o) => (
                      <tr key={o.id}>
                        <td className="px-4 py-3 font-mono text-xs">{o.domain}</td>
                        <td className="px-4 py-3 text-slate-300">{o.source_name}</td>
                        <td className="px-4 py-3 text-xs text-slate-400">
                          {o.registered_at ?? "unknown"}
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-300">
                          {new Date(o.first_seen_at).toLocaleString()}
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-400">
                          {o.launch_estimate
                            ? `${o.launch_estimate} (${o.launch_estimate_confidence ?? "unrated"})`
                            : "none"}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </section>
          </div>
        )}

        {tab === "scans" && (
          <div className="space-y-6">
            <section className="grid gap-3 sm:grid-cols-4">
              {scanners.map((s) => (
                <div
                  key={s.name}
                  className="rounded-xl border border-slate-800 bg-slate-900/60 p-4"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold uppercase text-slate-100">{s.name}</span>
                    <Badge value={s.available ? "authorized" : "passive_only"} />
                  </div>
                  <p className="mt-1 text-xs text-slate-400">
                    {s.supported_test_types.join(", ")}
                  </p>
                </div>
              ))}
            </section>

            <section className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
              <div className="border-b border-slate-800 px-4 py-3 text-sm font-medium">
                Scan Jobs ({scans.length})
              </div>
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Scanner</th>
                    <th className="px-4 py-3">Test Type</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Target URL</th>
                    <th className="px-4 py-3">Error / Note</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {scans.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-6 text-center text-slate-400">
                        No scan jobs queued yet.
                      </td>
                    </tr>
                  ) : (
                    scans.map((s) => (
                      <tr key={s.id}>
                        <td className="px-4 py-3 text-xs font-medium uppercase text-slate-200">
                          {s.scanner_name}
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-400">{s.test_type}</td>
                        <td className="px-4 py-3">
                          <Badge value={s.status} />
                        </td>
                        <td className="px-4 py-3 font-mono text-xs text-slate-300">
                          {s.requested_url}
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-400">
                          {s.error_message ?? "—"}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </section>

            <section className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
              <div className="border-b border-slate-800 px-4 py-3 text-sm font-medium">
                Findings ({findings.length})
              </div>
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Severity</th>
                    <th className="px-4 py-3">Title</th>
                    <th className="px-4 py-3">Scanner</th>
                    <th className="px-4 py-3">CWE / CVE</th>
                    <th className="px-4 py-3">Location</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {findings.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-4 py-6 text-center text-slate-400">
                        No findings stored yet.
                      </td>
                    </tr>
                  ) : (
                    findings.map((f) => (
                      <tr key={f.id}>
                        <td className="px-4 py-3">
                          <Badge value={f.severity} />
                        </td>
                        <td className="px-4 py-3 text-slate-200">{f.title}</td>
                        <td className="px-4 py-3 text-xs text-slate-400">{f.scanner_name}</td>
                        <td className="px-4 py-3 font-mono text-xs text-slate-300">
                          {f.cwe_id ?? f.cve_id ?? "unknown"}
                        </td>
                        <td className="px-4 py-3 font-mono text-xs text-slate-400">
                          {f.location}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </section>
          </div>
        )}

        {tab === "reports" && (
          <div className="space-y-6">
            <section className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
              <div className="border-b border-slate-800 px-4 py-3 text-sm font-medium">
                PDF Reports ({reports.length})
              </div>
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">Version</th>
                    <th className="px-4 py-3">SHA-256</th>
                    <th className="px-4 py-3">Download</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {reports.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="px-4 py-6 text-center text-slate-400">
                        No reports generated yet.
                      </td>
                    </tr>
                  ) : (
                    reports.map((r) => (
                      <tr key={r.id}>
                        <td className="px-4 py-3">{r.report_type}</td>
                        <td className="px-4 py-3">v{r.version}</td>
                        <td className="px-4 py-3 font-mono text-xs text-slate-400">
                          {r.sha256_hash.slice(0, 16)}…
                        </td>
                        <td className="px-4 py-3">
                          <a
                            href={`${API_BASE_URL}/api/v1/reports/${r.id}/download`}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-xs font-medium text-sky-400 hover:underline"
                          >
                            Download PDF
                          </a>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </section>

            <section className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
              <div className="border-b border-slate-800 px-4 py-3 text-sm font-medium">
                Disclosure Approval Inbox ({disclosures.length})
              </div>
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Subject</th>
                    <th className="px-4 py-3">Recipient</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {disclosures.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="px-4 py-6 text-center text-slate-400">
                        No disclosure drafts pending.
                      </td>
                    </tr>
                  ) : (
                    disclosures.map((d) => (
                      <tr key={d.id}>
                        <td className="px-4 py-3 text-slate-200">{d.subject}</td>
                        <td className="px-4 py-3 text-xs text-slate-300">{d.recipient}</td>
                        <td className="px-4 py-3">
                          <Badge value={d.status} />
                        </td>
                        <td className="space-x-2 px-4 py-3">
                          {d.status === "draft" && (
                            <button
                              type="button"
                              onClick={() => void handleApproveDisclosure(d.id)}
                              className="rounded border border-sky-700 px-2 py-1 text-xs text-sky-300 hover:bg-sky-950"
                            >
                              Approve
                            </button>
                          )}
                          {d.status === "approved" && (
                            <button
                              type="button"
                              onClick={() => void handleSendDisclosure(d.id)}
                              className="rounded border border-emerald-700 px-2 py-1 text-xs text-emerald-300 hover:bg-emerald-950"
                            >
                              Mark Sent
                            </button>
                          )}
                          {d.status === "sent" && (
                            <button
                              type="button"
                              onClick={() => void handleAcknowledgeDisclosure(d.id)}
                              className="rounded border border-indigo-700 px-2 py-1 text-xs text-indigo-300 hover:bg-indigo-950"
                            >
                              Acknowledge
                            </button>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </section>
          </div>
        )}

        {tab === "audit" && (
          <div className="space-y-6">
            <section className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
              <div className="border-b border-slate-800 px-4 py-3 text-sm font-medium">
                Authorization &amp; Security Audit Log ({auditLogs.length})
              </div>
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Action</th>
                    <th className="px-4 py-3">Decision</th>
                    <th className="px-4 py-3">Actor</th>
                    <th className="px-4 py-3">Reason</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {auditLogs.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="px-4 py-6 text-center text-slate-400">
                        No audit events yet.
                      </td>
                    </tr>
                  ) : (
                    auditLogs.map((log) => (
                      <tr key={log.id}>
                        <td className="px-4 py-3 font-mono text-xs text-slate-200">
                          {log.action}
                        </td>
                        <td className="px-4 py-3">
                          <Badge value={log.decision} />
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-400">{log.actor}</td>
                        <td className="px-4 py-3 text-xs text-slate-300">{log.reason}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </section>

            <section className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
              <div className="border-b border-slate-800 px-4 py-3 text-sm font-medium">
                AI Agent Execution Timeline ({agentRuns.length})
              </div>
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Provider / Model</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Tokens</th>
                    <th className="px-4 py-3">Latency</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {agentRuns.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="px-4 py-6 text-center text-slate-400">
                        No agent runs recorded yet.
                      </td>
                    </tr>
                  ) : (
                    agentRuns.map((run) => (
                      <tr key={run.id}>
                        <td className="px-4 py-3 text-xs text-slate-200">
                          {run.provider} / {run.model}
                        </td>
                        <td className="px-4 py-3">
                          <Badge value={run.status} />
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-400">
                          {run.prompt_tokens + run.completion_tokens}
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-400">
                          {run.latency_ms} ms
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </section>
          </div>
        )}
      </main>
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
      <p className="text-xs uppercase tracking-wider text-slate-400">{label}</p>
      <p className="mt-2 text-2xl font-semibold text-white">{value}</p>
    </div>
  );
}
