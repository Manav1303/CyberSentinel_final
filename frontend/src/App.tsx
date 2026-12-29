import { GoogleLogin } from "./GoogleLogin";
import { proposalHold, reviewChecks } from "./review";
import { selectRecords } from "./targetView";
import { accessFailure, connectionLabel, type AccessState } from "./connection";
import { Evaluation } from "./Evaluation";
import { FormEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ApiError,
  downloadReport,
  setAccessToken,
  hasAccessToken,
  AgentRunItem,
  AttackFamilyItem,
  AuditLogItem,
  AuthorizationCheckResult,
  AuthorizationItem,
  DisclosureItem,
  FindingItem,
  HealthResponse,
  PermissionRequestDraft,
  ReportItem,
  ScanJobItem,
  ScannerInfo,
  TargetItem,
  apiRequest,
} from "./api";

type TabId =
  | "evaluation"
  | "dashboard"
  | "targets"
  | "findings"
  | "scans"
  | "catalog"
  | "reports"
  | "disclosures"
  | "audit";

const BADGE_CLASS: Record<string, string> = {
  authorized: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  completed: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  resolved: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  allow: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  acknowledged: "bg-indigo-500/15 text-indigo-300 border-indigo-500/30",
  sent: "bg-indigo-500/15 text-indigo-300 border-indigo-500/30",
  approved: "bg-sky-500/15 text-sky-300 border-sky-500/30",
  in_progress: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  draft: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  queued: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  running: "bg-sky-500/15 text-sky-300 border-sky-500/30",
  passive_only: "bg-zinc-500/15 text-zinc-300 border-zinc-600/40",
  false_positive: "bg-zinc-500/15 text-zinc-300 border-zinc-600/40",
  info: "bg-blue-500/15 text-blue-300 border-blue-500/30",
  revoked: "bg-red-500/15 text-red-400 border-red-500/30",
  expired: "bg-red-500/15 text-red-400 border-red-500/30",
  blocked: "bg-red-500/15 text-red-400 border-red-500/30",
  failed: "bg-red-500/15 text-red-400 border-red-500/30",
  deny: "bg-red-500/15 text-red-400 border-red-500/30",
  critical: "bg-red-600/25 text-red-300 border-red-500/40",
  high: "bg-orange-500/20 text-orange-300 border-orange-500/40",
  medium: "bg-amber-500/20 text-amber-300 border-amber-500/40",
  low: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
};

function Badge({ value }: { value: string }) {
  const cls = BADGE_CLASS[value] ?? "bg-zinc-700/40 text-zinc-300 border-zinc-600/40";
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 text-[11px] font-medium ${cls}`}>
      {value.replace("_", " ")}
    </span>
  );
}

function ShieldLogo() {
  return (
    <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-rose-600/20 text-rose-500 ring-1 ring-rose-500/40">
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6l7-3z" />
        <path d="M9.5 12l1.8 1.8L15 10" />
      </svg>
    </div>
  );
}

function ScoreRing({
  grade,
  label,
  color,
  pct,
}: {
  grade: string;
  label: string;
  color: string;
  pct: number;
}) {
  const r = 56;
  const c = 2 * Math.PI * r;
  const offset = c - (Math.max(8, Math.min(100, pct)) / 100) * c;
  return (
    <div className="relative flex h-36 w-36 shrink-0 items-center justify-center">
      <svg viewBox="0 0 140 140" className="h-36 w-36 -rotate-90">
        <circle cx="70" cy="70" r={r} fill="none" stroke="#2c2e33" strokeWidth="11" />
        <circle
          cx="70"
          cy="70"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="11"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={offset}
        />
      </svg>
      <div className="absolute flex flex-col items-center text-center">
        <span className="text-4xl font-bold leading-none" style={{ color }}>
          {grade}
        </span>
        <span className="mt-1 text-[10px] font-semibold uppercase tracking-wider" style={{ color }}>
          {label}
        </span>
      </div>
    </div>
  );
}

function StatusDonut({
  total,
  segments,
}: {
  total: number;
  segments: { label: string; value: number; color: string }[];
}) {
  const r = 56;
  const c = 2 * Math.PI * r;
  const safeTotal = total > 0 ? total : 1;
  let running = 0;

  return (
    <div className="relative flex h-36 w-36 shrink-0 items-center justify-center">
      <svg viewBox="0 0 140 140" className="h-36 w-36 -rotate-90">
        <circle cx="70" cy="70" r={r} fill="none" stroke="#2c2e33" strokeWidth="11" />
        {total > 0 &&
          segments.map((seg) => {
            if (seg.value <= 0) return null;
            const len = (seg.value / safeTotal) * c;
            const dashOffset = -running;
            running += len;
            return (
              <circle
                key={seg.label}
                cx="70"
                cy="70"
                r={r}
                fill="none"
                stroke={seg.color}
                strokeWidth="11"
                strokeDasharray={`${len} ${c - len}`}
                strokeDashoffset={dashOffset}
              />
            );
          })}
      </svg>
      <div className="absolute flex flex-col items-center text-center">
        <span className="text-2xl font-bold text-white">{total}</span>
        <span className="text-[10px] text-zinc-400">Total Findings</span>
      </div>
    </div>
  );
}

function computeThreatGrade(counts: {
  critical: number;
  high: number;
  medium: number;
  low: number;
}) {
  if (counts.critical > 0) {
    return { grade: "F", label: "CRITICAL RISK", color: "#ef4444", pct: 95 };
  }
  if (counts.high > 0) {
    return { grade: "D", label: "HIGH RISK", color: "#f97316", pct: 78 };
  }
  if (counts.medium > 0) {
    return { grade: "C", label: "MODERATE RISK", color: "#eab308", pct: 60 };
  }
  if (counts.low > 0) {
    return { grade: "B", label: "LOW RISK", color: "#22c55e", pct: 35 };
  }
  return { grade: "A", label: "CLEAN BASELINE", color: "#22c55e", pct: 100 };
}

export default function App() {
  const [tab, setTab] = useState<TabId>("dashboard");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [generating, setGenerating] = useState<string | null>(null);
  const [manualLogin, setManualLogin] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);
  const [showInfoFeed, setShowInfoFeed] = useState(true);

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [targets, setTargets] = useState<TargetItem[]>([]);
  const [scanners, setScanners] = useState<ScannerInfo[]>([]);
  const [scans, setScans] = useState<ScanJobItem[]>([]);
  const [findings, setFindings] = useState<FindingItem[]>([]);
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [disclosures, setDisclosures] = useState<DisclosureItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [agentRuns, setAgentRuns] = useState<AgentRunItem[]>([]);
  const [authorizations, setAuthorizations] = useState<AuthorizationItem[]>([]);
  const [catalog, setCatalog] = useState<AttackFamilyItem[]>([]);

  // Target form state
  const [newUrl, setNewUrl] = useState("http://localhost:3000");
  const [newOrg, setNewOrg] = useState("CyberSentinel Lab");
  const [newMode, setNewMode] = useState<"lab" | "authorized">("lab");

  // Path A: Authorization / VDP Scope form state
  const [authTargetId, setAuthTargetId] = useState("");
  const [authEvidence, setAuthEvidence] = useState("");
  const [authVerifier, setAuthVerifier] = useState("");
  const [authHosts, setAuthHosts] = useState("");
  const [authExcludedPaths, setAuthExcludedPaths] = useState("/admin,/payments");
  const [authTestTypes, setAuthTestTypes] = useState("zap_baseline,web_passive");
  const [authRpm, setAuthRpm] = useState(20);
  const [authDays, setAuthDays] = useState(7);

  // Live Scope Check state
  const [checkUrl, setCheckUrl] = useState("");
  const [checkType, setCheckType] = useState("zap_baseline");
  const [checkResult, setCheckResult] = useState<AuthorizationCheckResult | null>(null);

  // Path B: Written Permission Draft state
  const [permissionDraft, setPermissionDraft] = useState<PermissionRequestDraft | null>(null);

  const [session, setSession] = useState<{
    actor: string; role: "admin" | "reviewer"; method: "google" | "token" | "local";
  } | null>(null);
  const [access, setAccess] = useState<AccessState>("checking");
  const [databaseDown, setDatabaseDown] = useState(false);
  const requestId = useRef(0);
  const loadAll = useCallback(async (submitted = false) => {
    const current = ++requestId.current;
    let checked = false;
    setDatabaseDown(false);
    setHealth(null);
    setLoading(true);
    setError(null);
    try {
      const h = await apiRequest<HealthResponse>("/api/v1/health");
      if (current !== requestId.current) return;
      checked = true;
      setHealth(h);
      if (h.status !== "ok" || h.database !== "connected") {
        setDatabaseDown(h.database !== "connected");
        throw new Error("Service health check failed.");
      }
      const identity = await apiRequest<NonNullable<typeof session>>("/api/v1/auth/session");
      if (current !== requestId.current) return;
      const t = await apiRequest<TargetItem[]>("/api/v1/targets");
      if (current !== requestId.current) return;
      const [sc, sj, f, rep, disc, logs, runs, auths, cat] = await Promise.all([
        apiRequest<ScannerInfo[]>("/api/v1/scanners"),
        apiRequest<ScanJobItem[]>("/api/v1/scans"),
        apiRequest<FindingItem[]>("/api/v1/findings"),
        apiRequest<ReportItem[]>("/api/v1/reports"),
        apiRequest<DisclosureItem[]>("/api/v1/disclosures"),
        apiRequest<AuditLogItem[]>("/api/v1/audit-logs"),
        apiRequest<AgentRunItem[]>("/api/v1/agents/runs"),
        apiRequest<AuthorizationItem[]>("/api/v1/authorizations"),
        apiRequest<AttackFamilyItem[]>("/api/v1/catalog/tests"),
      ]);
      if (current !== requestId.current) return;
      setSession(identity);
      setAccess("ready");
      setTargets(t);
      setScanners(sc);
      setScans(sj);
      setFindings(f);
      setReports(rep);
      setDisclosures(disc);
      setAuditLogs(logs);
      setAgentRuns(runs);
      setAuthorizations(auths);
      setCatalog(cat);
    } catch (err) {
      if (current !== requestId.current) return;
      const status = err instanceof ApiError ? err.status : undefined;
      if (!checked) setDatabaseDown(status === 503);
      const state = accessFailure(status, submitted);
      setSession(null);
      setAccess(state);
      setNotice(null);
      if (status === 401) setAccessToken("");
      if (state === "failed" || state === "denied") {
        setError(err instanceof Error ? err.message : "Failed to load dashboard data.");
      }
    } finally {
      if (current === requestId.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const severityCounts = useMemo(
    () => ({
      critical: findings.filter((f) => f.severity === "critical").length,
      high: findings.filter((f) => f.severity === "high").length,
      medium: findings.filter((f) => f.severity === "medium").length,
      low: findings.filter((f) => f.severity === "low").length,
      info: findings.filter((f) => f.severity === "info").length,
    }),
    [findings],
  );

  const statusCounts = useMemo(
    () => ({
      open: findings.filter((f) => f.status === "open").length,
      in_progress: findings.filter((f) => f.status === "in_progress").length,
      resolved: findings.filter((f) => f.status === "resolved").length,
      false_positive: findings.filter((f) => f.status === "false_positive").length,
    }),
    [findings],
  );

  const gradeInfo = useMemo(() => computeThreatGrade(severityCounts), [severityCounts]);

  const topRisks = useMemo(() => {
    const order: Record<string, number> = {
      critical: 0,
      high: 1,
      medium: 2,
      low: 3,
      info: 4,
    };
    return [...findings]
      .sort((a, b) => (order[a.severity] ?? 9) - (order[b.severity] ?? 9))
      .slice(0, 5);
  }, [findings]);

  const visibleFeed = useMemo(
    () =>
      showInfoFeed
        ? auditLogs.slice(0, 12)
        : auditLogs.filter((l) => l.decision !== "info").slice(0, 12),
    [auditLogs, showInfoFeed],
  );

  const handleCreateTarget = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await apiRequest<TargetItem>("/api/v1/targets", {
        method: "POST",
        body: JSON.stringify({
          url: newUrl,
          organization_name: newOrg,
          mode: newMode,
        }),
      });
      setNotice("Target registered as passive_only. Grant authorization before scanning.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create target.");
    }
  };

  const handleGenerateReport = async (targetId: string) => {
    setError(null);
    setNotice(null);
    if (generating) return;
    setGenerating(targetId);
    try {
      const report = await apiRequest<ReportItem>("/api/v1/reports", {
        method: "POST",
        body: JSON.stringify({ target_id: targetId, report_type: "executive" }),
      });
      setNotice(`PDF version ${report.version} is ready in Reports.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not generate report.");
    } finally {
      setGenerating(null);
    }
  };

  const handleGrantAuthorization = async (e: FormEvent) => {
    e.preventDefault();
    if (!authTargetId) {
      setError("Select a target first.");
      return;
    }
    setError(null);
    setNotice(null);
    const now = new Date();
    const expires = new Date(now.getTime() + authDays * 24 * 60 * 60 * 1000);
    const target = targets.find((t) => t.id === authTargetId);
    const hosts = authHosts
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const allowedHosts = hosts.length > 0 ? hosts : target ? [target.hostname] : [];
    const excludedPaths = authExcludedPaths
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    const allowedTestTypes = authTestTypes
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    try {
      await apiRequest<AuthorizationItem>("/api/v1/authorizations", {
        method: "POST",
        body: JSON.stringify({
          target_id: authTargetId,
          evidence_reference: authEvidence.trim(),
          verified_by: authVerifier.trim(),
          valid_from: now.toISOString(),
          expires_at: expires.toISOString(),
          scope_rules: [
            {
              allowed_hosts: allowedHosts,
              allowed_paths: ["/"],
              excluded_paths: excludedPaths,
              allowed_test_types: allowedTestTypes,
              max_requests_per_minute: Number(authRpm) || 20,
              max_concurrency: 2,
              expires_at: expires.toISOString(),
            },
          ],
        }),
      });
      setAuthEvidence("");
      setNotice("Authorization recorded. Target is now authorized within defined scope.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not record authorization.");
    }
  };

  const handleRevokeAuthorization = async (id: string) => {
    setError(null);
    setNotice(null);
    try {
      await apiRequest<AuthorizationItem>(`/api/v1/authorizations/${id}/revoke`, {
        method: "POST",
      });
      setNotice("Authorization revoked. Target set to revoked.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not revoke authorization.");
    }
  };

  const handleCheckScope = async (e: FormEvent) => {
    e.preventDefault();
    if (!authTargetId || !checkUrl.trim()) return;
    setError(null);
    try {
      const result = await apiRequest<AuthorizationCheckResult>(
        "/api/v1/authorizations/check",
        {
          method: "POST",
          body: JSON.stringify({
            target_id: authTargetId,
            requested_url: checkUrl.trim(),
            test_type: checkType.trim(),
            actor: "dashboard-scope-check",
          }),
        },
      );
      setCheckResult(result);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Scope check failed.");
    }
  };

  const handleDraftPermissionRequest = async (targetId: string) => {
    setError(null);
    try {
      const draft = await apiRequest<PermissionRequestDraft>(
        `/api/v1/targets/${targetId}/permission-request-draft`,
        { method: "POST" },
      );
      setPermissionDraft(draft);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not generate permission draft.");
    }
  };

  const handleDisclosureAction = async (
    id: string,
    action: "approve" | "send" | "acknowledge",
  ) => {
    setError(null);
    try {
      const path = `/api/v1/disclosures/${id}/${action}`;
      const body =
        action === "approve"
          ? JSON.stringify({ approved_by: "dashboard-reviewer" })
          : undefined;
      await apiRequest<DisclosureItem>(path, { method: "POST", body });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Could not ${action} disclosure.`);
    }
  };

  const [viewId, setViewId] = useState("");
  const visibleFindings = selectRecords(findings, viewId);
  const visibleReports = selectRecords(reports, viewId);
  const latestProposals = useMemo(() => {
    const byFinding = new Map<string, AgentRunItem>();
    for (const run of agentRuns) {
      if (run.finding_id && run.status === "completed" && !byFinding.has(run.finding_id)) {
        byFinding.set(run.finding_id, run);
      }
    }
    return byFinding;
  }, [agentRuns]);
  const navItems: { id: TabId; label: string; count?: number }[] = [
    { id: "evaluation", label: "Agent Evaluation" },
    { id: "dashboard", label: "Dashboard" },
    { id: "findings", label: "Risks & Findings", count: visibleFindings.length },
    { id: "targets", label: "Targets & Auth", count: targets.length },
    { id: "scans", label: "Scans & Checks", count: scans.length },
    { id: "catalog", label: "Attack Catalog", count: catalog.length },
    { id: "reports", label: "Reports", count: visibleReports.length },
    { id: "disclosures", label: "Disclosures", count: disclosures.length },
    { id: "audit", label: "Audit & Agents", count: auditLogs.length },
  ];

  const targetUrls = useMemo(
    () => new Map(targets.map(target => [target.id, target.canonical_url])),
    [targets],
  );
  const ready = access === "ready";
  const canManage = ready && session?.role === "admin";
  const signIn = access === "signed-out" || access === "invalid";
  const isHealthy = health?.status === "ok" && health?.database === "connected";
  const pageTitle = navItems.find((n) => n.id === tab)?.label ?? "Dashboard";

  return (
    <div className="flex min-h-screen bg-[#121316] text-zinc-100">
      {/* Left Sidebar */}
      <aside className="hidden w-60 shrink-0 flex-col border-r border-[#26282e] bg-[#17181c] md:flex">
        <div className="flex items-center gap-3 border-b border-[#26282e] px-5 py-4">
          <ShieldLogo />
          <div className="min-w-0">
            <div className="truncate text-sm font-bold tracking-wide text-white">
              Cyber<span className="text-rose-500">Sentinel</span>
            </div>
            <div className="text-[10px] text-zinc-500">Authorized Assessment</div>
          </div>
        </div>

        <nav className="flex-1 space-y-1 px-3 py-4" aria-label="Sidebar navigation">
          {navItems.map((item) => {
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setTab(item.id)}
                className={`flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm transition ${
                  active
                    ? "bg-[#26282e] font-medium text-white"
                    : "text-zinc-400 hover:bg-[#1f2026] hover:text-zinc-200"
                }`}
              >
                <span>{item.label}</span>
                {ready && typeof item.count === "number" && (
                  <span
                    className={`rounded px-1.5 py-0.5 text-[11px] font-medium ${
                      active ? "bg-zinc-700 text-zinc-100" : "bg-[#23252b] text-zinc-400"
                    }`}
                  >
                    {item.count}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="border-t border-[#26282e] px-5 py-3 text-[11px] text-zinc-500">
          v{health?.version ?? "0.1.0"} · {health?.environment ?? "development"}
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Bar */}
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[#26282e] bg-[#1a1b20] px-6 py-3.5">
          <div className="flex items-center gap-3">
            <h1 className="text-lg font-semibold text-white">{pageTitle}</h1>
            <span className="hidden rounded border border-sky-500/30 bg-sky-500/10 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider text-sky-300 lg:inline-block">
              Passive Discovery ≠ Scan Permission
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            {!hasAccessToken() && <GoogleLogin setManual={setManualLogin} onLogin={token => {
              setAccessToken(token);
              void loadAll(true);
            }} />}
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium ${
                loading ? "border-zinc-600 text-zinc-300" : isHealthy
                  ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-400"
                  : "border-red-500/30 bg-red-500/10 text-red-400"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  loading ? "bg-zinc-400" : isHealthy ? "bg-emerald-400" : "bg-red-400"
                }`}
              />
              {connectionLabel(isHealthy, loading, databaseDown)}
            </span>
            <button
              type="button"
              onClick={() => void loadAll()}
              disabled={loading}
              className="rounded-md border border-[#32353d] bg-[#23252b] px-3 py-1.5 text-xs font-medium text-zinc-200 hover:bg-[#2c2f37] disabled:opacity-50"
            >
              {loading ? "Syncing..." : "Refresh"}
            </button>
            {hasAccessToken() && (
              <button type="button" className="min-h-10 px-2 text-xs text-zinc-300" onClick={() => {
                ++requestId.current;
                setAccessToken("");
                setSession(null);
                setAccess("signed-out");
                window.location.reload();
              }}>
                Sign out
              </button>
            )}
          </div>
        </header>
        {ready && session && (
          <div aria-label="Account access" role="group"
            className="flex flex-wrap items-center gap-2 border-b border-zinc-800 px-4 py-2 text-xs text-zinc-300 sm:px-6">
            <span className="max-w-full truncate font-medium text-white">{session.actor}</span>
            <span className="rounded bg-sky-400/10 px-2 py-1 text-sky-200">
              {canManage ? "Administrator" : "Reviewer"}
            </span>
            <span>{session.method === "local" ? "Local development" :
              session.method === "google" ? "Google" : "Access token"}</span>
            {!canManage && <span className="text-zinc-400">You can review findings, update their status and download reports.</span>}
          </div>
        )}

        <nav aria-label="Mobile navigation" className="flex gap-2 overflow-x-auto border-b border-zinc-800 bg-[#17181c] px-3 py-2 md:hidden">
          {navItems.map(item => (
            <button key={item.id} type="button" aria-current={tab === item.id ? "page" : undefined}
              onClick={() => setTab(item.id)}
              className={`min-h-11 shrink-0 rounded-lg px-3 text-sm font-medium ${
                tab === item.id ? "bg-rose-700 text-white" : "bg-[#23252b] text-zinc-200"
              }`}>
              {item.label}
            </button>
          ))}
        </nav>

        <main className="min-w-0 flex-1 p-3 sm:p-5">
          {error && (
            <div role="alert" className="mb-4 break-words rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-2.5 text-sm text-red-300">
              {error}
            </div>
          )}
          <div role="status" aria-live="polite" aria-atomic="true">
            {(notice || generating) && (
              <div className="mb-4 flex items-center justify-between gap-3 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-sm text-emerald-200">
                <span>{notice || "Generating PDF..."}</span>
                {notice && <button type="button" className="min-h-11 underline" onClick={() => setNotice(null)}>Dismiss</button>}
              </div>
            )}
          </div>

          <div hidden={tab !== "evaluation"}><Evaluation /></div>
          {tab !== "evaluation" && signIn && !manualLogin && (
            <p role="status" className="p-4 text-sm text-zinc-200">
              {access === "invalid" ? "Account not approved or sign-in expired. Try again with an approved Google account." : "Use Google sign-in above to open your dashboard."}
            </p>
          )}
          {tab !== "evaluation" && signIn && manualLogin && (
            <form className="mx-auto mt-8 max-w-md rounded-xl border border-zinc-700 bg-[#1a1b20] p-6"
              onSubmit={event => {
                event.preventDefault();
                const token = String(new FormData(event.currentTarget).get("token") ?? "").trim();
                if (!token || loading) return;
                setAccessToken(token);
                event.currentTarget.reset();
                void loadAll(true);
              }}>
              <h2 className="text-lg font-semibold">Sign in to CyberSentinel</h2>
              <p className="my-3 text-sm text-zinc-400">Use your admin or reviewer token to load live data. Reloading clears your session.</p>
              <label className="block text-sm">Access token
                <input type="password" autoComplete="off" required name="token" disabled={loading}
                  pattern=".*\S.*" placeholder="Paste your access token"
                  className="mt-2 w-full rounded border border-zinc-600 bg-zinc-900 p-3 focus:border-sky-400" />
              </label>
              {access === "invalid" && !loading && <p role="alert" className="mt-2 text-sm text-rose-300">
                Sign-in failed. Check your account or access token.
              </p>}
              <button disabled={loading} className="mt-4 w-full rounded bg-rose-600 py-2 font-medium text-white disabled:opacity-60">
                {loading ? "Connecting..." : "Sign in"}
              </button>
            </form>
          )}
          {tab !== "evaluation" && !signIn && !ready && (
            <section role="status" className="rounded-xl border border-zinc-800 bg-[#1a1b20] p-6">
              <h2 className="font-semibold text-white">
                {loading ? "Loading dashboard" : access === "denied" ? "Access denied" : "Dashboard data unavailable"}
              </h2>
              <p className="mt-2 text-sm text-zinc-400">
                {loading ? "Checking the connection." : "Select Refresh to retry. Agent Evaluation remains available offline."}
              </p>
            </section>
          )}
          {ready && <>
          {tab === "dashboard" && !loading && (
            <div className="grid gap-4 xl:grid-cols-12">
              {/* Center/Left Main Panels */}
              <div className="space-y-4 xl:col-span-8">
                {/* 4 KPI Cards */}
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <KpiCard label="Targets" value={targets.length} sub="Registered assets" />
                  <KpiCard label="Findings" value={findings.length} sub="Detected issues" />
                  <KpiCard label="Scan Jobs" value={scans.length} sub="Authorized runs" />
                  <KpiCard
                    label="Software / Tools"
                    value={scanners.length}
                    sub={`${scanners.filter((s) => s.available).length} ready locally`}
                  />
                </div>

                {/* Two Donut Cards */}
                <div className="grid gap-4 lg:grid-cols-2">
                  <section className="rounded-xl border border-[#2a2c32] bg-[#1c1d22] p-5">
                    <h2 className="mb-4 text-sm font-semibold text-white">
                      Global Security Score
                    </h2>
                    <div className="flex flex-col items-center gap-5 sm:flex-row">
                      <ScoreRing
                        grade={gradeInfo.grade}
                        label={gradeInfo.label}
                        color={gradeInfo.color}
                        pct={gradeInfo.pct}
                      />
                      <div className="w-full space-y-2 text-xs">
                        <MetricRow label="Critical" value={severityCounts.critical} color="bg-red-600" />
                        <MetricRow label="High" value={severityCounts.high} color="bg-orange-500" />
                        <MetricRow label="Medium" value={severityCounts.medium} color="bg-amber-500" />
                        <MetricRow label="Low" value={severityCounts.low} color="bg-emerald-500" />
                        <MetricRow label="Informational" value={severityCounts.info} color="bg-blue-500" />
                      </div>
                    </div>
                  </section>

                  <section className="rounded-xl border border-[#2a2c32] bg-[#1c1d22] p-5">
                    <h2 className="mb-4 text-sm font-semibold text-white">Risk Status</h2>
                    <div className="flex flex-col items-center gap-5 sm:flex-row">
                      <StatusDonut
                        total={findings.length}
                        segments={[
                          { label: "Open", value: statusCounts.open, color: "#ef4444" },
                          {
                            label: "In Progress",
                            value: statusCounts.in_progress,
                            color: "#f97316",
                          },
                          {
                            label: "Resolved",
                            value: statusCounts.resolved,
                            color: "#22c55e",
                          },
                          {
                            label: "False Positive",
                            value: statusCounts.false_positive,
                            color: "#71717a",
                          },
                        ]}
                      />
                      <div className="w-full space-y-2 text-xs">
                        <MetricRow label="Open" value={statusCounts.open} color="bg-red-600" />
                        <MetricRow
                          label="In Progress"
                          value={statusCounts.in_progress}
                          color="bg-orange-500"
                        />
                        <MetricRow
                          label="Resolved"
                          value={statusCounts.resolved}
                          color="bg-emerald-500"
                        />
                        <MetricRow
                          label="False Positive"
                          value={statusCounts.false_positive}
                          color="bg-zinc-500"
                        />
                      </div>
                    </div>
                  </section>
                </div>

                {/* Top Risks & Latest Checks */}
                <div className="grid gap-4 lg:grid-cols-2">
                  <section className="rounded-xl border border-[#2a2c32] bg-[#1c1d22] p-5">
                    <div className="mb-3 flex items-center justify-between">
                      <h2 className="text-sm font-semibold text-white">Top Risks</h2>
                      <button
                        type="button"
                        onClick={() => { setViewId(""); setTab("findings"); }}
                        className="text-[11px] text-zinc-400 hover:text-white"
                      >
                        View all →
                      </button>
                    </div>
                    {topRisks.length === 0 ? (
                      <div className="rounded-lg border border-dashed border-[#32353d] px-4 py-8 text-center text-xs text-zinc-500">
                        No findings recorded yet. Run an authorized lab scan to populate.
                      </div>
                    ) : (
                      <div className="space-y-2">
                        {topRisks.map((f) => (
                          <div
                            key={f.id}
                            className="flex items-center justify-between gap-3 rounded-lg border border-[#2a2c32] bg-[#22242a] px-3 py-2.5"
                          >
                            <div className="min-w-0">
                              <p className="truncate text-xs font-medium text-zinc-100">
                                {f.title}
                              </p>
                              <p className="truncate font-mono text-[10px] text-zinc-400">
                                {f.cwe_id ?? f.cve_id ?? "unmapped"} · {f.location}
                              </p>
                            </div>
                            <Badge value={f.severity} />
                          </div>
                        ))}
                      </div>
                    )}
                  </section>

                  <section className="rounded-xl border border-[#2a2c32] bg-[#1c1d22] p-5">
                    <div className="mb-3 flex items-center justify-between">
                      <h2 className="text-sm font-semibold text-white">Latest Checks</h2>
                      <button
                        type="button"
                        onClick={() => setTab("scans")}
                        className="text-[11px] text-zinc-400 hover:text-white"
                      >
                        View all →
                      </button>
                    </div>
                    <div className="space-y-2">
                      {scans.length === 0
                        ? scanners.map((s) => (
                            <div
                              key={s.name}
                              className="flex items-center justify-between gap-3 rounded-lg border border-[#2a2c32] bg-[#22242a] px-3 py-2.5"
                            >
                              <div>
                                <p className="text-xs font-medium uppercase text-zinc-100">
                                  {s.name} Adapter
                                </p>
                                <p className="text-[10px] text-zinc-500">
                                  {s.supported_test_types.join(", ")}
                                </p>
                              </div>
                              <Badge value={s.available ? "authorized" : "passive_only"} />
                            </div>
                          ))
                        : scans.slice(0, 5).map((s) => (
                            <div
                              key={s.id}
                              className="flex items-center justify-between gap-3 rounded-lg border border-[#2a2c32] bg-[#22242a] px-3 py-2.5"
                            >
                              <div className="min-w-0">
                                <p className="truncate text-xs font-medium uppercase text-zinc-100">
                                  {s.scanner_name} · {s.test_type}
                                </p>
                                <p className="truncate font-mono text-[10px] text-zinc-400">
                                  {s.requested_url}
                                </p>
                              </div>
                              <Badge value={s.status} />
                            </div>
                          ))}
                    </div>
                  </section>
                </div>
              </div>

              {/* Right Column: Live Activity Feed */}
              <aside className="rounded-xl border border-[#2a2c32] bg-[#1c1d22] p-5 xl:col-span-4">
                <div className="mb-4 flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-white">Activity Feed</h2>
                  <label className="flex cursor-pointer items-center gap-2 text-[11px] text-zinc-400">
                    <span>Show Informational</span>
                    <input
                      type="checkbox"
                      checked={showInfoFeed}
                      onChange={(e) => setShowInfoFeed(e.target.checked)}
                      className="accent-rose-500"
                    />
                  </label>
                </div>
                {visibleFeed.length === 0 ? (
                  <div className="rounded-lg border border-dashed border-[#32353d] px-4 py-10 text-center text-xs text-zinc-500">
                    No matching audit events yet.
                  </div>
                ) : (
                  <div className="space-y-2.5">
                    {visibleFeed.map((log) => (
                      <div
                        key={log.id}
                        className="rounded-lg border border-[#2a2c32] bg-[#22242a] p-3"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-[11px] font-semibold text-zinc-100">
                            {log.action}
                          </span>
                          <Badge value={log.decision} />
                        </div>
                        <p className="mt-1 text-xs text-zinc-300">{log.reason}</p>
                        <p className="mt-1 text-[10px] text-zinc-500">
                          {log.actor} · {new Date(log.created_at).toLocaleString()}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </aside>
            </div>
          )}

          {tab === "targets" && (
            <div className="space-y-4">
              {canManage && <form
                onSubmit={(e) => void handleCreateTarget(e)}
                className="grid gap-3 rounded-xl border border-[#2a2c32] bg-[#1c1d22] p-5 sm:grid-cols-5"
              >
                <input
                  value={newUrl}
                  onChange={(e) => setNewUrl(e.target.value)}
                  placeholder="http://localhost:3000"
                  className="rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100 sm:col-span-2"
                  required
                />
                <input
                  value={newOrg}
                  onChange={(e) => setNewOrg(e.target.value)}
                  placeholder="Organization"
                  className="rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100"
                  required
                />
                <select
                  value={newMode}
                  onChange={(e) => setNewMode(e.target.value as "lab" | "authorized")}
                  className="rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100"
                >
                  <option value="lab">Lab Mode</option>
                  <option value="authorized">Authorized Mode</option>
                </select>
                <button
                  type="submit"
                  className="rounded-lg bg-rose-600 px-4 py-2 text-sm font-medium text-white hover:bg-rose-500"
                >
                  Register Target
                </button>
              </form>}

              <DataTable
                headers={["Canonical URL", "Organization", "Mode", "Status", "Actions"]}
                empty="No targets registered yet."
                rowCount={targets.length}
              >
                {targets.map((t) => (
                  <tr key={t.id} className="hover:bg-[#22242a]">
                    <td className="px-4 py-3 font-mono text-xs text-zinc-200">{t.canonical_url}</td>
                    <td className="px-4 py-3 text-zinc-300">{t.organization_name}</td>
                    <td className="px-4 py-3"><Badge value={t.mode} /></td>
                    <td className="px-4 py-3"><Badge value={t.status} /></td>
                    <td className="space-x-2 px-4 py-3">
                      <button type="button" className="text-xs font-medium text-sky-300 hover:underline"
                        onClick={() => { setViewId(t.id); setTab("findings"); }}>
                        View findings &amp; reports
                      </button>
                      {canManage && <>
                      {t.status === "passive_only" && (
                        <button
                          type="button"
                          onClick={() => void handleDraftPermissionRequest(t.id)}
                          className="rounded border border-amber-500/40 px-2.5 py-1 text-xs text-amber-300 hover:bg-amber-500/10"
                        >
                          Draft Permission
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => {
                          setAuthTargetId(t.id);
                          setAuthHosts(t.hostname);
                          setCheckUrl(t.canonical_url);
                        }}
                        className="rounded border border-sky-500/40 px-2.5 py-1 text-xs text-sky-300 hover:bg-sky-500/10"
                      >
                        Select for Auth
                      </button>
                      <button
                        type="button"
                        disabled={generating !== null}
                        onClick={() => void handleGenerateReport(t.id)}
                        className="rounded border border-[#3a3d46] px-2.5 py-1 text-xs text-zinc-200 hover:bg-[#2c2f37]"
                      >
                        {generating === t.id ? "Generating PDF..." : "Generate PDF"}
                      </button>
                      </>}
                    </td>
                  </tr>
                ))}
              </DataTable>

              {permissionDraft && (
                <section className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-5">
                  <div className="mb-2 flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-amber-200">
                      Path B — Written Permission Request Draft
                    </h3>
                    <div className="space-x-2">
                      <button
                        type="button"
                        onClick={() => {
                          void navigator.clipboard?.writeText(
                            `To: ${permissionDraft.recipient}\nSubject: ${permissionDraft.subject}\n\n${permissionDraft.body}`,
                          );
                          setNotice(`Copied permission request for ${permissionDraft.recipient}.`);
                        }}
                        className="rounded border border-amber-500/40 px-2.5 py-1 text-xs text-amber-200 hover:bg-amber-500/20"
                      >
                        Copy Draft
                      </button>
                      <button
                        type="button"
                        onClick={() => setPermissionDraft(null)}
                        className="rounded border border-zinc-600 px-2.5 py-1 text-xs text-zinc-300 hover:bg-zinc-800"
                      >
                        Close
                      </button>
                    </div>
                  </div>
                  <p className="text-xs text-amber-100/90">
                    <strong>To:</strong> {permissionDraft.recipient} ·{" "}
                    <strong>Subject:</strong> {permissionDraft.subject}
                  </p>
                  <pre className="mt-2 whitespace-pre-wrap rounded-lg border border-[#32353d] bg-[#121316] p-3 font-sans text-xs text-zinc-200">
                    {permissionDraft.body}
                  </pre>
                  <p className="mt-2 text-[11px] text-amber-300/90">{permissionDraft.note}</p>
                </section>
              )}

              {canManage && <div className="grid gap-4 lg:grid-cols-2">
                {/* Path A: Grant Authorization / Record VDP Scope */}
                <form
                  onSubmit={(e) => void handleGrantAuthorization(e)}
                  className="space-y-3 rounded-xl border border-[#2a2c32] bg-[#1c1d22] p-5"
                >
                  <h3 className="text-sm font-semibold text-white">
                    Path A / C — Grant Authorization &amp; Scope Rules
                  </h3>
                  <select
                    value={authTargetId}
                    onChange={(e) => {
                      setAuthTargetId(e.target.value);
                      const found = targets.find((x) => x.id === e.target.value);
                      if (found) {
                        setAuthHosts(found.hostname);
                        setCheckUrl(found.canonical_url);
                      }
                    }}
                    className="w-full rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100"
                    required
                  >
                    <option value="">Select target...</option>
                    {targets.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.canonical_url} ({t.mode} · {t.status})
                      </option>
                    ))}
                  </select>
                  <input
                    value={authEvidence}
                    onChange={(e) => setAuthEvidence(e.target.value)}
                    placeholder="Evidence URL (e.g. VDP / security.txt / signed RoE / lab)"
                    className="w-full rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100"
                    required
                  />
                  <div className="grid gap-3 sm:grid-cols-2">
                    <input
                      value={authVerifier}
                      onChange={(e) => setAuthVerifier(e.target.value)}
                      placeholder="Verified by (email / name)"
                      className="rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100"
                      required
                    />
                    <input
                      value={authHosts}
                      onChange={(e) => setAuthHosts(e.target.value)}
                      placeholder="Allowed hosts (comma-sep)"
                      className="rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100"
                      required
                    />
                  </div>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <input
                      value={authExcludedPaths}
                      onChange={(e) => setAuthExcludedPaths(e.target.value)}
                      placeholder="Excluded paths (/admin,/payments)"
                      className="rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100"
                    />
                    <input
                      value={authTestTypes}
                      onChange={(e) => setAuthTestTypes(e.target.value)}
                      placeholder="Allowed test types"
                      className="rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100"
                    />
                  </div>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <input
                      type="number"
                      min={1}
                      max={600}
                      value={authRpm}
                      onChange={(e) => setAuthRpm(Number(e.target.value))}
                      placeholder="Max req/min"
                      className="rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100"
                    />
                    <input
                      type="number"
                      min={1}
                      max={365}
                      value={authDays}
                      onChange={(e) => setAuthDays(Number(e.target.value))}
                      placeholder="Valid days"
                      className="rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100"
                    />
                  </div>
                  <button
                    type="submit"
                    className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500"
                  >
                    Record Authorization
                  </button>
                </form>

                {/* Live Scope Check Tester */}
                <form
                  onSubmit={(e) => void handleCheckScope(e)}
                  className="space-y-3 rounded-xl border border-[#2a2c32] bg-[#1c1d22] p-5"
                >
                  <h3 className="text-sm font-semibold text-white">
                    Live Authorization &amp; Scope Check
                  </h3>
                  <p className="text-xs text-zinc-400">
                    Tests the server-side deny-by-default gateway (and logs the decision in the
                    Activity Feed).
                  </p>
                  <input
                    value={checkUrl}
                    onChange={(e) => setCheckUrl(e.target.value)}
                    placeholder="Requested URL (e.g. http://localhost:3000/login)"
                    className="w-full rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100"
                    required
                  />
                  <input
                    value={checkType}
                    onChange={(e) => setCheckType(e.target.value)}
                    placeholder="Test type (zap_baseline, web_passive)"
                    className="w-full rounded-lg border border-[#32353d] bg-[#121316] px-3 py-2 text-sm text-zinc-100"
                    required
                  />
                  <button
                    type="submit"
                    className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-medium text-white hover:bg-sky-500"
                  >
                    Check Scope
                  </button>
                  {checkResult && (
                    <div
                      className={`rounded-lg border px-3 py-2.5 text-xs ${
                        checkResult.allowed
                          ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                          : "border-red-500/40 bg-red-500/10 text-red-300"
                      }`}
                    >
                      <strong>{checkResult.allowed ? "ALLOWED" : "DENIED"}:</strong>{" "}
                      {checkResult.reason}
                      {checkResult.allowed && checkResult.max_requests_per_minute && (
                        <div className="mt-1 text-[11px]">
                          Limit: {checkResult.max_requests_per_minute} req/min · Concurrency:{" "}
                          {checkResult.max_concurrency}
                        </div>
                      )}
                    </div>
                  )}
                </form>
              </div>}

              <DataTable
                headers={["Evidence Ref", "Verified By", "Status", "Expires", "Actions"]}
                empty="No authorizations recorded yet."
                rowCount={authorizations.length}
              >
                {authorizations.map((a) => (
                  <tr key={a.id} className="hover:bg-[#22242a]">
                    <td className="px-4 py-3 font-mono text-xs text-zinc-200">
                      {a.evidence_reference}
                    </td>
                    <td className="px-4 py-3 text-xs text-zinc-300">{a.verified_by}</td>
                    <td className="px-4 py-3"><Badge value={a.status} /></td>
                    <td className="px-4 py-3 text-xs text-zinc-400">
                      {new Date(a.expires_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3">
                      {canManage && a.status === "active" && (
                        <button
                          type="button"
                          onClick={() => void handleRevokeAuthorization(a.id)}
                          className="rounded border border-red-500/40 px-2.5 py-1 text-xs text-red-300 hover:bg-red-500/10"
                        >
                          Revoke
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </DataTable>
            </div>
          )}

          {(tab === "findings" || tab === "reports") && (
            <section className="mb-4 flex flex-wrap items-center gap-3 rounded-xl border border-zinc-800 bg-[#1a1b20] p-4 text-sm">
              <label className="flex min-w-0 flex-1 flex-wrap items-center gap-3">
                Target
                <select className="min-w-0 max-w-full rounded border border-zinc-700 bg-zinc-900 p-2"
                  value={viewId} onChange={event => setViewId(event.target.value)}>
                  <option value="">All targets</option>
                  {viewId && !targetUrls.has(viewId) && <option value={viewId}>Target unavailable</option>}
                  {targets.map(t => <option key={t.id} value={t.id}>{t.canonical_url}</option>)}
                </select>
              </label>
              {(["findings", "reports"] as const).map(section => (
                <button key={section} aria-pressed={tab === section} onClick={() => setTab(section)}
                  className="rounded px-3 py-2 capitalize text-zinc-300 aria-pressed:bg-sky-900 aria-pressed:text-white">
                  {section} ({section === "findings" ? visibleFindings.length : visibleReports.length})
                </button>
              ))}
            </section>
          )}
          {tab === "findings" && (
            <DataTable
              headers={["Target", "Severity", "Title", "Scanner", "CWE / CVE", "Status", "Location"]}
              empty={viewId ? "No findings for this target." : "No findings stored yet."}
              rowCount={visibleFindings.length}
            >
              {visibleFindings.map((f) => (
                <tr key={f.id} className="hover:bg-[#22242a]">
                  <td className="max-w-xs whitespace-normal break-all px-4 py-3 text-xs text-zinc-300">
                    {targetUrls.get(f.target_id) ?? f.target_id}
                  </td>
                  <td className="px-4 py-3"><Badge value={f.severity} /></td>
                  <td className="px-4 py-3 text-zinc-200">{f.title}<div className="text-xs text-zinc-400">Confidence: {f.confidence}</div>
                    <ProposalReview run={latestProposals.get(f.id)} />
                  </td>
                  <td className="px-4 py-3 text-xs uppercase text-zinc-400">{f.scanner_name}</td>
                  <td className="px-4 py-3 font-mono text-xs text-zinc-300">
                    {f.cwe_id ?? f.cve_id ?? "unknown"}
                  </td>
                  <td className="px-4 py-3">
                    <Badge value={f.status} />
                    <FindingReview finding={f} refresh={loadAll} />
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-zinc-400">{f.location}</td>
                </tr>
              ))}
            </DataTable>
          )}

          {tab === "scans" && (
            <div className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {scanners.map((s) => (
                  <div
                    key={s.name}
                    className="rounded-xl border border-[#2a2c32] bg-[#1c1d22] p-4"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-semibold uppercase text-white">{s.name}</span>
                      <Badge value={s.available ? "authorized" : "passive_only"} />
                    </div>
                    <p className="mt-2 text-xs text-zinc-400">
                      {s.supported_test_types.join(", ")}
                    </p>
                  </div>
                ))}
              </div>
              <DataTable
                headers={["Scanner", "Test Type", "Status", "Target URL", "Error / Note"]}
                empty="No scan jobs queued yet."
                rowCount={scans.length}
              >
                {scans.map((s) => (
                  <tr key={s.id} className="hover:bg-[#22242a]">
                    <td className="px-4 py-3 text-xs font-semibold uppercase text-zinc-200">
                      {s.scanner_name}
                    </td>
                    <td className="px-4 py-3 text-xs text-zinc-400">{s.test_type}</td>
                    <td className="px-4 py-3"><Badge value={s.status} /></td>
                    <td className="px-4 py-3 font-mono text-xs text-zinc-300">{s.requested_url}</td>
                    <td className="px-4 py-3 text-xs text-zinc-400">{s.error_message ?? "—"}</td>
                  </tr>
                ))}
              </DataTable>
            </div>
          )}

          {tab === "catalog" && (
            <DataTable
              headers={["Tier", "Attack Family", "Adapter", "Test Type", "CWE", "Auto-Eligible"]}
              empty="No attack catalog entries loaded."
              rowCount={catalog.length}
            >
              {catalog.map((c) => (
                <tr key={c.id} className="hover:bg-[#22242a]">
                  <td className="px-4 py-3">
                    <span className="rounded border border-zinc-600/50 bg-zinc-800 px-2 py-0.5 text-[11px] font-semibold text-zinc-200">
                      Tier {c.tier}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-medium text-zinc-200">{c.name}</div>
                    <div className="text-[11px] text-zinc-500">{c.description}</div>
                  </td>
                  <td className="px-4 py-3 font-mono text-xs uppercase text-zinc-300">
                    {c.scanner_adapter ?? "manual"}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-zinc-400">
                    {c.required_test_type}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-zinc-300">
                    {c.cwe_id ?? "—"}
                  </td>
                  <td className="px-4 py-3">
                    <Badge value={c.auto_eligible ? "allow" : "draft"} />
                  </td>
                </tr>
              ))}
            </DataTable>
          )}

          {tab === "reports" && (
            <DataTable
              headers={["Target", "Type", "Version", "SHA-256", "Created", "Download"]}
              empty={viewId ? "No reports for this target." : "No reports generated yet."}
              rowCount={visibleReports.length}
            >
              {visibleReports.map((r) => (
                <tr key={r.id} className="hover:bg-[#22242a]">
                  <td className="max-w-xs whitespace-normal break-all px-4 py-3 text-xs text-zinc-300">
                    {targetUrls.get(r.target_id) ?? r.target_id}
                  </td>
                  <td className="px-4 py-3 capitalize text-zinc-200">{r.report_type}</td>
                  <td className="px-4 py-3 text-zinc-300">v{r.version}</td>
                  <td className="px-4 py-3 font-mono text-xs text-zinc-400">
                    {r.sha256_hash.slice(0, 16)}…
                  </td>
                  <td className="px-4 py-3 text-xs text-zinc-400">
                    {new Date(r.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3">
                    <button type="button" className="text-xs text-sky-400 hover:underline"
                      onClick={() => void downloadReport(r.id).catch(err => setError(err.message))}>
                      Download PDF
                    </button>
                  </td>
                </tr>
              ))}
            </DataTable>
          )}

          {tab === "disclosures" && (
            <div className="space-y-4">
              {disclosures.some((d) => d.status === "draft" || d.status === "approved") && (
                <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
                  <strong className="font-semibold">Manual Send Required:</strong> Automatic
                  outbound email is disabled. Review each drafted disclosure, copy the text, and
                  send it manually to the verified target security contact before clicking{" "}
                  <span className="font-medium">Mark Sent</span>.
                </div>
              )}
              <DataTable
                headers={["Subject", "Recipient", "Status", "Approved By", "Actions"]}
                empty="No disclosure drafts pending."
                rowCount={disclosures.length}
              >
                {disclosures.map((d) => (
                  <tr key={d.id} className="hover:bg-[#22242a]">
                    <td className="px-4 py-3 text-zinc-200">{d.subject}</td>
                    <td className="px-4 py-3 text-xs text-zinc-300">{d.recipient}</td>
                    <td className="px-4 py-3"><Badge value={d.status} /></td>
                    <td className="px-4 py-3 text-xs text-zinc-400">{d.approved_by ?? "—"}</td>
                    <td className="space-x-2 px-4 py-3">
                      <button
                        type="button"
                        onClick={() => {
                          void navigator.clipboard?.writeText(
                            `To: ${d.recipient}\nSubject: ${d.subject}\n\n${d.body}`,
                          );
                          setNotice(`Copied draft for ${d.recipient} to clipboard.`);
                        }}
                        className="rounded border border-[#3a3d46] px-2 py-1 text-xs text-zinc-200 hover:bg-[#2c2f37]"
                      >
                        Copy Draft
                      </button>
                      {canManage && d.status === "draft" && (
                        <button
                          type="button"
                          onClick={() => void handleDisclosureAction(d.id, "approve")}
                          className="rounded border border-sky-500/40 px-2 py-1 text-xs text-sky-300 hover:bg-sky-500/10"
                        >
                          Approve
                        </button>
                      )}
                      {canManage && d.status === "approved" && (
                        <button
                          type="button"
                          onClick={() => void handleDisclosureAction(d.id, "send")}
                          className="rounded border border-emerald-500/40 px-2 py-1 text-xs text-emerald-300 hover:bg-emerald-500/10"
                        >
                          Mark Sent
                        </button>
                      )}
                      {canManage && d.status === "sent" && (
                        <button
                          type="button"
                          onClick={() => void handleDisclosureAction(d.id, "acknowledge")}
                          className="rounded border border-indigo-500/40 px-2 py-1 text-xs text-indigo-300 hover:bg-indigo-500/10"
                        >
                          Acknowledge
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </DataTable>
            </div>
          )}

          {tab === "audit" && (
            <div className="space-y-4">
              <DataTable
                headers={["Action", "Decision", "Actor", "Reason", "Time"]}
                empty="No audit events yet."
                rowCount={auditLogs.length}
              >
                {auditLogs.map((log) => (
                  <tr key={log.id} className="hover:bg-[#22242a]">
                    <td className="px-4 py-3 font-mono text-xs text-zinc-200">{log.action}</td>
                    <td className="px-4 py-3"><Badge value={log.decision} /></td>
                    <td className="px-4 py-3 text-xs text-zinc-400">{log.actor}</td>
                    <td className="px-4 py-3 text-xs text-zinc-300">{log.reason}</td>
                    <td className="px-4 py-3 text-xs text-zinc-500">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </DataTable>

              <DataTable
                headers={["Provider / Model", "Status", "Tokens", "Latency", "Time"]}
                empty="No agent runs recorded yet."
                rowCount={agentRuns.length}
              >
                {agentRuns.map((run) => (
                  <tr key={run.id} className="hover:bg-[#22242a]">
                    <td className="px-4 py-3 text-xs text-zinc-200">
                      {run.provider} / {run.model}
                      {run.status === "completed" && <ProposalReview run={run} />}
                    </td>
                    <td className="px-4 py-3"><Badge value={run.status} /></td>
                    <td className="px-4 py-3 text-xs text-zinc-400">
                      {run.prompt_tokens + run.completion_tokens}
                    </td>
                    <td className="px-4 py-3 text-xs text-zinc-400">{run.latency_ms} ms</td>
                    <td className="px-4 py-3 text-xs text-zinc-500">
                      {new Date(run.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </DataTable>
            </div>
          )}
          </>}
        </main>
      </div>
    </div>
  );
}

function KpiCard({
  label,
  value,
  sub,
}: {
  label: string;
  value: number;
  sub: string;
}) {
  return (
    <div className="rounded-xl border border-[#2a2c32] bg-[#1c1d22] p-5">
      <p className="text-xs font-medium text-zinc-400">{label}</p>
      <p className="mt-2 text-3xl font-bold tracking-tight text-white">{value}</p>
      <p className="mt-1 text-[11px] text-zinc-500">{sub}</p>
    </div>
  );
}

function MetricRow({
  label,
  value,
  color,
}: {
  label: string;
  value: number;
  color: string;
}) {
  return (
    <div className="flex items-center justify-between border-b border-[#26282e] pb-1.5 last:border-b-0">
      <div className="flex items-center gap-2">
        <span
          className={`inline-flex min-w-[2.25rem] items-center justify-center rounded px-1.5 py-0.5 text-[11px] font-bold text-white ${color}`}
        >
          {value}
        </span>
        <span className="text-zinc-300">{label}</span>
      </div>
      <span className="text-[11px] text-zinc-500">{value}</span>
    </div>
  );
}

function DataTable({
  headers,
  empty,
  rowCount,
  children,
}: {
  headers: string[];
  empty: string;
  rowCount: number;
  children: React.ReactNode;
}) {
  return (
    <section className="overflow-x-auto rounded-xl border border-[#2a2c32] bg-[#1c1d22]">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-[#2a2c32] bg-[#202228] text-xs uppercase text-zinc-400">
          <tr>
            {headers.map((h) => (
              <th key={h} className="px-4 py-3 font-medium">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#26282e]">
          {rowCount === 0 ? (
            <tr>
              <td
                colSpan={headers.length}
                className="px-4 py-8 text-center text-xs text-zinc-500"
              >
                {empty}
              </td>
            </tr>
          ) : (
            children
          )}
        </tbody>
      </table>
    </section>
  );
}


function FindingReview({ finding, refresh }: { finding: FindingItem; refresh: () => Promise<void> }) {
  type Entry = AuditLogItem & { metadata_json: { previous: string; status: string } };
  const [history, setHistory] = useState<Entry[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [pending, setPending] = useState(false);
  const path = `/api/v1/findings/${finding.id}`;
  useEffect(() => {
    if (!open) return;
    let active = true;
    setHistory([]);
    setHistoryError("");
    setPending(true);
    apiRequest<Entry[]>(path + "/history")
      .then(rows => { if (active) setHistory(rows); })
      .catch(() => { if (active) setHistoryError("History unavailable. Close and reopen to retry."); })
      .finally(() => { if (active) setPending(false); });
    return () => { active = false; };
  }, [open, path, finding.status]);
  return (
    <details className="mt-2 text-xs text-zinc-300" open={open}
      onToggle={event => setOpen(event.currentTarget.open)}>
      <summary className="cursor-pointer text-sky-400">Review &amp; history</summary>
      <form key={finding.status} className="mt-2 grid gap-2" onSubmit={async event => {
        event.preventDefault();
        const values = new FormData(event.currentTarget);
        setBusy(true);
        setError("");
        try {
          await apiRequest(path + "/status", {
            method: "PATCH",
            body: JSON.stringify({ previous: finding.status, status: values.get("status"),
              reason: values.get("reason") }),
          });
          await refresh();
        } catch (e) {
          setError(e instanceof Error ? e.message : "Update failed");
        } finally { setBusy(false); }
      }}>
        <select required name="status" aria-label="New status" defaultValue="" className="bg-zinc-800 p-2">
          <option value="" disabled>Choose status</option>
          {["open", "in_progress", "resolved", "false_positive"].filter(s => s !== finding.status)
            .map(s => <option value={s} key={s}>{s.replace("_", " ")}</option>)}
        </select>
        <input required name="reason" maxLength={500} placeholder="Reason or verification note"
          aria-label="Reason" className="bg-zinc-800 p-2" />
        <button disabled={busy} className="rounded bg-sky-900 p-2">Save status</button>
      </form>
      {error && <p role="alert">{error}</p>}
      <h4 className="mt-3 font-medium text-white">Status history</h4>
      {pending && <p role="status">Loading history...</p>}
      {historyError && <p role="alert">{historyError}</p>}
      {!pending && !historyError && !history.length && <p>No status changes recorded.</p>}
      {history.map(h => <p key={h.id} className="mt-2 max-w-xs whitespace-normal break-words">
        <span className="block font-medium text-sky-200">
          {h.metadata_json.previous.replace("_", " ")} &rarr; {h.metadata_json.status.replace("_", " ")}
        </span>
        {h.reason}
        <span className="block text-zinc-400">{h.actor} &middot; {new Date(h.created_at).toLocaleString()}</span>
      </p>)}
    </details>
  );
}


function ProposalReview({ run }: { run?: AgentRunItem }) {
  if (!run) return <p className="mt-1 text-xs text-zinc-500">No completed AI review</p>;
  const review = run.analysis_output?.local_review;
  const evidence = run.observed_evidence;
  const inference = run.analysis_output?.ai_inference;
  const hold = proposalHold(evidence?.evidence_id, inference?.validation?.is_evidence_sufficient);
  const proposal = inference?.remediation_proposal;
  const steps = proposal && typeof proposal === "object" && "steps" in proposal
    && Array.isArray(proposal.steps) ? proposal.steps.filter(
      (step): step is string => typeof step === "string" && !!step.trim()
    ) : [];
  return (
    <details className="mt-2 min-w-56 max-w-md whitespace-normal break-words text-xs leading-5">
      <summary className="cursor-pointer text-sky-300">{hold ? "Review evidence" : "Review proposed fix"}</summary>
      <div className="mt-2 space-y-2 rounded border border-zinc-700 bg-zinc-900 p-3">
        <h4 className="font-semibold text-white">Recorded observation</h4>
        <p>{evidence?.title || "No title recorded"} &middot; Confidence: {evidence?.confidence ?? review?.confidence ?? "unknown"}</p>
        <p>Evidence ID: {evidence?.evidence_id || "Not linked"}</p>
        {hold ? (
          <div className="rounded border border-amber-500/30 bg-amber-500/5 p-2 text-amber-200">
            <h4 className="font-semibold">Evidence review required</h4>
            <p>{hold}</p>
            <p>Compare the complete final record with the expected staging result. Document any missing fields or conflicting records.</p>
          </div>
        ) : <>
          <h4 className="font-semibold text-white">Review checklist</h4>
          <ul className="list-disc pl-4 text-amber-200">
            {reviewChecks(evidence?.evidence_id, review?.background?.length ?? 0, steps.length)
              .map(check => <li key={check}>{check}</li>)}
          </ul>
          <h4 className="font-semibold text-white">AI suggestion</h4>
          {steps.length ? <ol className="list-decimal pl-4">
            {steps.map((step, i) => <li key={i}>{step}</li>)}
          </ol> : <p>No structured steps recorded.</p>}
        </>}
        <h4 className="font-semibold text-white">Background references</h4>
        {review?.background?.length ? review.background.map(ref => (
          <p key={ref.chunk_id}>{ref.title} ({ref.cwe}) &middot; {ref.source} {ref.version}</p>
        )) : <p>No matching references.</p>}
        <p className="text-amber-300">{review?.guidance || "Developer review required before use."}</p>
      </div>
    </details>
  );
}
