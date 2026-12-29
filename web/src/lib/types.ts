export type UserRole = "citizen" | "bank_agent" | "bank_admin";

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  bank_customer_id: string;
  role: UserRole;
  employee_id?: string | null;
  department?: string | null;
  bank_name: string;
  safety_score: number;
  xp_points: number;
  streak_days: number;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserProfile;
}

export type ScamInputType = "upi" | "phone" | "sms" | "url" | "qr";

export interface ScamCheckResult {
  id: string;
  input_type: ScamInputType;
  input_value_masked: string;
  trust_score: number;
  risk_level: "green" | "yellow" | "red";
  verdict: string;
  category: string;
  reasons: string[];
  recommendations: string[];
  report_count_match: number;
  llm_enriched: boolean;
  created_at: string;
}

export interface PublicStats {
  total_scans: number;
  scams_blocked: number;
  estimated_inr_saved: number;
  active_decoys: number;
  leaks_caught: number;
  verified_handshakes: number;
}

export interface ScamReport {
  id: string;
  category: string;
  title: string;
  description: string;
  scammer_identifier: string;
  money_lost: boolean;
  amount_inr?: number | null;
  txn_ref?: string | null;
  channel: string;
  report_count: number;
  region: string;
  status: string;
  attachments_json: Array<Record<string, unknown>>;
  created_at: string;
}

export interface ScamReportCreateResponse {
  report: ScamReport;
  recommended_channel: "chakshu" | "cybercrime_1930";
  next_steps: string[];
  portal_url: string;
  evidence_pack_ready: boolean;
  reference_code: string;
}

export interface EvidencePack {
  reference_code: string;
  generated_at: string;
  helpline: string;
  portal_url: string;
  report: ScamReport;
  checklist: string[];
  formatted_summary_text: string;
}

export interface BankAlias {
  id: string;
  alias_email: string;
  bank_or_vendor: string;
  purpose: string;
  status: "active" | "leaked" | "killed";
  forwarded_count: number;
  leak_source?: string | null;
  leaked_at?: string | null;
  killed_at?: string | null;
  created_at: string;
}

export interface HygieneItem {
  id: string;
  label: string;
  completed: boolean;
  weight: number;
  action_hint: string;
}

export interface HandshakeSession {
  id: string;
  user_id: string;
  customer_name?: string | null;
  bank_customer_id?: string | null;
  bank_name: string;
  agent_id: string;
  agent_name: string;
  department: string;
  reason: string;
  current_code: string;
  seconds_remaining: number;
  status: "active" | "verified" | "expired" | "cancelled";
  expires_at: string;
  created_at: string;
}

export interface VaultOverview {
  safety_score: number;
  active_aliases: number;
  leaked_aliases: number;
  killed_aliases: number;
  total_scam_checks: number;
  guardians_count: number;
  xp_points: number;
  streak_days: number;
  hygiene_checklist: HygieneItem[];
  active_handshake?: HandshakeSession | null;
}

export interface TimelineEvent {
  id: string;
  event_type: string;
  title: string;
  description: string;
  severity: "info" | "safe" | "caution" | "critical";
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface TrustedGuardian {
  id: string;
  name: string;
  phone: string;
  email: string;
  relationship_label: string;
  is_primary: boolean;
  created_at: string;
}

export interface CanaryDecoy {
  id: string;
  bank_name: string;
  decoy_name: string;
  watermarked_email: string;
  watermarked_phone: string;
  dummy_account_masked: string;
  target_system: string;
  table_name: string;
  api_key_fingerprint: string;
  status: "armed" | "triggered" | "contained";
  last_triggered_at?: string | null;
  created_at: string;
}

export interface TripwireAlert {
  id: string;
  decoy_id?: string | null;
  decoy_name?: string | null;
  trigger_type: string;
  staff_id: string;
  api_key_masked: string;
  ip_address: string;
  table_name: string;
  severity: string;
  payload_json: Record<string, unknown>;
  status: "active" | "contained";
  contained_by?: string | null;
  contained_at?: string | null;
  created_at: string;
}

export interface MuleIntelEntry {
  id: string;
  upi_id: string;
  risk_score: number;
  category: string;
  reporting_banks_count: number;
  primary_bank: string;
  region: string;
  report_count: number;
  status: string;
  last_seen_at: string;
}

export interface MuleIntelDashboard {
  entries: MuleIntelEntry[];
  hotspots_by_bank: Array<{ bank: string; reports: number }>;
  weekly_trend: Array<{ day: string; flagged: number; frozen: number; canaryHits: number }>;
  category_breakdown: Array<{ category: string; reports: number }>;
}

export interface BankApiLog {
  id: string;
  method: string;
  endpoint: string;
  api_key_masked: string;
  status_code: number;
  event_type: string;
  latency_ms: number;
  payload_summary: string;
  created_at: string;
}

export interface DemoSimulationResult {
  scenario: string;
  summary: string;
  event_id: string;
  ws_delivered: Record<string, number>;
  details: Record<string, unknown>;
}
