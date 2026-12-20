import { useCallback, useEffect, useState } from "react";

interface HealthResponse {
  status: string;
  service: string;
  environment: string;
  version: string;
  database: string;
}

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const checkHealth = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/health`);
      const data = (await response.json()) as HealthResponse;
      setHealth(data);
      if (!response.ok) {
        setError(`API returned HTTP ${response.status}`);
      }
    } catch (err) {
      setHealth(null);
      setError(
        err instanceof Error ? err.message : "Failed to reach backend API",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void checkHealth();
  }, [checkHealth]);

  const isHealthy = health?.status === "ok" && health?.database === "connected";

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/70">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-white">
              CyberSentinel
            </h1>
            <p className="text-xs text-slate-400">
              AI-Powered Security Intelligence &amp; Authorized Assessment
            </p>
          </div>
          <span className="rounded-full border border-slate-700 bg-slate-800 px-3 py-1 text-xs font-medium text-slate-300">
            Phase 1 Foundation
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-6 py-10">
        <section className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-medium text-white">
                System Connectivity
              </h2>
              <p className="mt-1 text-sm text-slate-400">
                Live health check against{" "}
                <code className="rounded bg-slate-800 px-1.5 py-0.5 text-xs text-slate-200">
                  {API_BASE_URL}/api/v1/health
                </code>
              </p>
            </div>
            <button
              type="button"
              onClick={() => void checkHealth()}
              disabled={loading}
              className="rounded-lg border border-slate-700 bg-slate-800 px-4 py-2 text-sm font-medium text-slate-200 transition hover:bg-slate-700 disabled:opacity-50"
            >
              {loading ? "Checking..." : "Refresh"}
            </button>
          </div>

          <div className="mt-6 grid gap-4 sm:grid-cols-3">
            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-4">
              <p className="text-xs uppercase tracking-wider text-slate-400">
                API Status
              </p>
              <p className="mt-2 text-base font-semibold">
                {loading ? (
                  <span className="text-slate-400">Checking...</span>
                ) : isHealthy ? (
                  <span className="text-emerald-400">Connected (ok)</span>
                ) : (
                  <span className="text-rose-400">
                    {health?.status ?? "Unavailable"}
                  </span>
                )}
              </p>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-4">
              <p className="text-xs uppercase tracking-wider text-slate-400">
                PostgreSQL
              </p>
              <p className="mt-2 text-base font-semibold">
                {loading ? (
                  <span className="text-slate-400">Checking...</span>
                ) : health?.database === "connected" ? (
                  <span className="text-emerald-400">Connected</span>
                ) : (
                  <span className="text-rose-400">
                    {health?.database ?? "Unavailable"}
                  </span>
                )}
              </p>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-4">
              <p className="text-xs uppercase tracking-wider text-slate-400">
                Environment
              </p>
              <p className="mt-2 text-base font-semibold text-slate-200">
                {health ? `${health.environment} (v${health.version})` : "—"}
              </p>
            </div>
          </div>

          {error && (
            <div className="mt-4 rounded-lg border border-rose-900/60 bg-rose-950/40 px-4 py-3 text-sm text-rose-300">
              {error}
            </div>
          )}
        </section>

        <section className="mt-6 rounded-xl border border-slate-800 bg-slate-900/40 p-6">
          <h3 className="text-sm font-medium text-slate-200">
            Security Invariant
          </h3>
          <p className="mt-1 text-sm text-slate-400">
            Passive discovery never authorizes active testing. All active
            assessments require server-side authorization and scope verification
            (Phase 2+).
          </p>
        </section>
      </main>
    </div>
  );
}
