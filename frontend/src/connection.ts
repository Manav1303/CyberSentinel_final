export type AccessState = "checking" | "signed-out" | "invalid" | "denied" | "failed" | "ready";

export function accessFailure(status: number | undefined, submitted: boolean): AccessState {
  if (status === 401) return submitted ? "invalid" : "signed-out";
  return status === 403 ? "denied" : "failed";
}

export function connectionLabel(healthy: boolean, checking: boolean, databaseDown: boolean) {
  if (checking) return "Checking connection";
  if (healthy) return "API & DB Online";
  return databaseDown ? "Database unavailable" : "API unavailable";
}
