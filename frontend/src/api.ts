export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export interface HealthResponse {
  status: string;
  service: string;
  environment: string;
  version: string;
  database: string;
}

export interface TargetItem {
  id: string;
  canonical_url: string;
  hostname: string;
  owner_name: string;
  organization_name: string;
  contact_email: string | null;
  mode: "lab" | "authorized";
  status:
    | "passive_only"
    | "authorization_pending"
    | "authorized"
    | "expired"
    | "revoked";
  created_at: string;
}

export interface ScannerInfo {
  name: string;
  supported_test_types: string[];
  available: boolean;
  default_timeout_seconds: number;
}

export interface ScanJobItem {
  id: string;
  target_id: string;
  scanner_name: string;
  test_type: string;
  requested_url: string;
  status: "queued" | "running" | "completed" | "failed" | "cancelled" | "blocked";
  error_message: string | null;
  created_at: string;
}

export interface FindingItem {
  id: string;
  target_id: string;
  scan_job_id: string;
  scanner_name: string;
  rule_id: string;
  title: string;
  severity: "critical" | "high" | "medium" | "low" | "info";
  confidence: string;
  cwe_id: string | null;
  cve_id: string | null;
  location: string;
  status: string;
}

export interface DomainObservationItem {
  id: string;
  domain: string;
  source_name: string;
  registered_at: string | null;
  first_seen_at: string;
  observed_at: string;
  launch_estimate: string | null;
  launch_estimate_confidence: string | null;
  technology_fingerprints: string[];
  public_security_contact: string | null;
}

export interface ReportItem {
  id: string;
  target_id: string;
  report_type: string;
  version: number;
  sha256_hash: string;
  created_at: string;
}

export interface DisclosureItem {
  id: string;
  finding_id: string;
  recipient: string;
  subject: string;
  body: string;
  status: "draft" | "approved" | "sent" | "acknowledged" | "closed";
  approved_by: string | null;
  created_at: string;
}

export interface AuditLogItem {
  id: string;
  actor: string;
  action: string;
  resource_type: string;
  decision: "allow" | "deny" | "info";
  reason: string;
  created_at: string;
}

export interface AgentRunItem {
  id: string;
  workflow_name: string;
  finding_id: string | null;
  provider: string;
  model: string;
  status: "running" | "completed" | "failed";
  prompt_tokens: number;
  completion_tokens: number;
  latency_ms: number;
  error_message: string | null;
  created_at: string;
}

export interface ScopeRuleItem {
  id: string;
  allowed_hosts: string[];
  allowed_paths: string[];
  excluded_paths: string[];
  allowed_test_types: string[];
  max_requests_per_minute: number;
  max_concurrency: number;
  expires_at: string;
}

export interface AuthorizationItem {
  id: string;
  target_id: string;
  evidence_reference: string;
  authority_notes: string | null;
  verified_by: string;
  status: "pending" | "active" | "expired" | "revoked";
  valid_from: string;
  expires_at: string;
  scope_rules: ScopeRuleItem[];
}

export interface AuthorizationCheckResult {
  allowed: boolean;
  reason: string;
  target_id: string;
  authorization_id: string | null;
  max_requests_per_minute: number | null;
  max_concurrency: number | null;
}

export interface PermissionRequestDraft {
  target_id: string;
  recipient: string;
  subject: string;
  body: string;
  note: string;
}

export interface AttackFamilyItem {
  id: string;
  name: string;
  tier: string;
  tier_label: string;
  cwe_id: string | null;
  scanner_adapter: string | null;
  required_test_type: string;
  auto_eligible: boolean;
  requires_test_accounts: boolean;
  requires_sandbox: boolean;
  description: string;
}

export async function apiRequest<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody.detail) detail = errBody.detail;
    } catch {
      // Keep generic HTTP status message
    }
    throw new Error(detail);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}
