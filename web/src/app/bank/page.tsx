"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  Building2,
  CheckCircle2,
  Database,
  Download,
  Lock,
  PhoneCall,
  Plus,
  Radio,
  ShieldAlert,
  Webhook,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch, downloadWithAuth } from "@/lib/api";
import { clearSession, getStoredUser, getToken, saveSession } from "@/lib/auth";
import { useCanaryWebSocket, type WsEnvelope } from "@/lib/ws";
import type {
  AuthResponse,
  BankApiLog,
  CanaryDecoy,
  HandshakeSession,
  MuleIntelDashboard,
  TripwireAlert,
  UserProfile,
} from "@/lib/types";
import { SiteNavbar } from "@/components/layout/SiteNavbar";
import { PortalShell } from "@/components/layout/PortalShell";
import { CountdownRing, GlassCard, StatusBadge, timeAgo } from "@/components/ui/primitives";

export default function BankPortalPage() {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [authReady, setAuthReady] = useState(false);
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState("war-room");
  const [decoys, setDecoys] = useState<CanaryDecoy[]>([]);
  const [tripwires, setTripwires] = useState<TripwireAlert[]>([]);
  const [handshakes, setHandshakes] = useState<HandshakeSession[]>([]);
  const [muleData, setMuleData] = useState<MuleIntelDashboard | null>(null);
  const [logs, setLogs] = useState<BankApiLog[]>([]);
  const [flashAlert, setFlashAlert] = useState<string | null>(null);

  // Forms
  const [decoyBank, setDecoyBank] = useState("HDFC Bank");
  const [decoySystem, setDecoySystem] = useState("Loan Origination CRM");
  const [decoyTable, setDecoyTable] = useState("crm_loan_leads_q4");

  const [hsCustomerId, setHsCustomerId] = useState("CV-HDFC-10482");
  const [hsReason, setHsReason] = useState("Credit Card Verification");
  const [liveHandshake, setLiveHandshake] = useState<HandshakeSession | null>(null);
  const [hsSeconds, setHsSeconds] = useState(0);

  const refreshAll = useCallback(async () => {
    if (!getToken("bank")) return;
    try {
      const [dc, tw, hs, mi, lg] = await Promise.all([
        apiFetch<CanaryDecoy[]>("/api/v1/bank/decoys", { scope: "bank" }),
        apiFetch<TripwireAlert[]>("/api/v1/bank/tripwires", { scope: "bank" }),
        apiFetch<HandshakeSession[]>("/api/v1/bank/handshakes", { scope: "bank" }),
        apiFetch<MuleIntelDashboard>("/api/v1/bank/mule-intel", { scope: "bank" }),
        apiFetch<BankApiLog[]>("/api/v1/bank/logs", { scope: "bank" }),
      ]);
      setDecoys(dc);
      setTripwires(tw);
      setHandshakes(hs);
      setMuleData(mi);
      setLogs(lg);
      const activeHs = hs.find((h) => h.status === "active" && h.seconds_remaining > 0);
      if (activeHs) {
        setLiveHandshake(activeHs);
        setHsSeconds(activeHs.seconds_remaining);
      }
    } catch {
      // keep previous view
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      const token = getToken("bank");
      const stored = getStoredUser("bank");
      if (token && stored) {
        setUser(stored);
      }
      setAuthReady(true);
    }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (!user) return;
    const timer = window.setTimeout(() => {
      void refreshAll();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [user, refreshAll]);

  useEffect(() => {
    if (!liveHandshake || liveHandshake.status !== "active" || hsSeconds <= 0) return;
    const t = setInterval(() => {
      setHsSeconds((prev) => {
        if (prev <= 1) {
          setLiveHandshake(null);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(t);
  }, [liveHandshake, hsSeconds]);

  const handleWsEvent = useCallback(
    (env: WsEnvelope) => {
      if ((env.event === "TRIPWIRE_ALERT" || env.event === "DURESS_ALERT") && env.data) {
        const label =
          env.event === "DURESS_ALERT"
            ? `SILENT DURESS FLAG: Citizen ${String(env.data.staff_id)} triggered Panic PIN`
            : `CRITICAL TRIPWIRE: ${String(env.data.trigger_type)} on ${String(env.data.table_name)} by ${String(env.data.staff_id)}`;
        setFlashAlert(label);
        void refreshAll();
      } else if (env.event === "HANDSHAKE_TRIGGERED" && env.data) {
        const hs = env.data as unknown as HandshakeSession;
        setLiveHandshake(hs);
        setHsSeconds(hs.seconds_remaining || 30);
        void refreshAll();
      } else if (
        env.event === "SESSION_CONTAINED" ||
        env.event === "HANDSHAKE_VERIFIED" ||
        env.event === "API_LOG_CREATED"
      ) {
        void refreshAll();
      }
    },
    [refreshAll]
  );

  const { connected: wsConnected } = useCanaryWebSocket(
    user ? "/ws/bank/war-room" : null,
    handleWsEvent
  );

  const handleDemoBankLogin = async (role: "bank_admin" | "bank_agent") => {
    setAuthLoading(true);
    setAuthError(null);
    try {
      const res = await apiFetch<AuthResponse>("/api/v1/auth/demo-login", {
        method: "POST",
        body: JSON.stringify({ role }),
      });
      saveSession("bank", res.access_token, res.user);
      setUser(res.user);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Bank login failed.");
    } finally {
      setAuthLoading(false);
    }
  };

  const handleCreateDecoy = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch<CanaryDecoy>("/api/v1/bank/decoys", {
      method: "POST",
      scope: "bank",
      body: JSON.stringify({
        bank_name: decoyBank,
        target_system: decoySystem,
        table_name: decoyTable,
      }),
    });
    void refreshAll();
  };

  const handleContain = async (alertId: string) => {
    await apiFetch<TripwireAlert>(`/api/v1/bank/tripwires/${alertId}/contain`, {
      method: "POST",
      scope: "bank",
    });
    setFlashAlert(null);
    void refreshAll();
  };

  const handleTriggerHandshake = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiFetch<HandshakeSession>("/api/v1/bank/handshakes", {
      method: "POST",
      scope: "bank",
      body: JSON.stringify({ customer_id: hsCustomerId.trim(), reason: hsReason.trim() }),
    });
    setLiveHandshake(res);
    setHsSeconds(res.seconds_remaining || 30);
    void refreshAll();
  };

  if (!authReady) return null;

  if (!user) {
    return (
      <div className="flex min-h-screen flex-col">
        <SiteNavbar />
        <main className="mx-auto flex w-full max-w-lg flex-1 items-center px-4 py-16">
          <GlassCard className="w-full p-8">
            <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-cyan-500/12 text-cyan-300">
              <Building2 className="h-6 w-6" />
            </div>
            <h1 className="mt-5 text-2xl font-bold tracking-tight text-white">
              Bank Security &amp; SOC Portal
            </h1>
            <p className="mt-2 text-sm leading-relaxed text-slate-400">
              Manage Canary honeytokens, monitor real-time tripwire breaches, issue 30-second
              agent handshakes, and review cross-bank mule UPI intelligence.
            </p>
            <div className="mt-6 space-y-3">
              <button
                type="button"
                id="bank-admin-login-btn"
                disabled={authLoading}
                onClick={() => void handleDemoBankLogin("bank_admin")}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-cyan-500 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-60"
              >
                Enter as SOC Admin — Vikram Rao (SOC-9001)
              </button>
              <button
                type="button"
                id="bank-agent-login-btn"
                disabled={authLoading}
                onClick={() => void handleDemoBankLogin("bank_agent")}
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-white/15 bg-white/[0.06] px-4 py-3 text-sm font-semibold text-white transition hover:bg-white/[0.12] disabled:opacity-60"
              >
                Enter as Support Agent — Priya Nair (AG-4412)
              </button>
            </div>
            {authError && (
              <div className="mt-4 rounded-xl border border-red-500/35 bg-red-500/10 px-3 py-2 text-xs text-red-200">
                {authError}
              </div>
            )}
          </GlassCard>
        </main>
      </div>
    );
  }

  const activeAlerts = tripwires.filter((t) => t.status === "active");

  return (
    <PortalShell
      title="Bank SOC"
      subtitle={`${user.bank_name} · ${user.department || "Cyber Defense Command"}`}
      wsConnected={wsConnected}
      userLabel={user.full_name}
      userMeta={user.employee_id || user.role}
      onLogout={() => {
        clearSession("bank");
        setUser(null);
      }}
      activeId={activeTab}
      onSelect={setActiveTab}
      items={[
        {
          id: "war-room",
          label: "War Room",
          icon: <Radio className="h-4 w-4" />,
          badge: activeAlerts.length,
        },
        { id: "decoys", label: "Canary Decoys", icon: <Database className="h-4 w-4" /> },
        { id: "handshake", label: "Agent Handshake", icon: <PhoneCall className="h-4 w-4" /> },
        { id: "mule-intel", label: "Mule Intel", icon: <BarChart3 className="h-4 w-4" /> },
        { id: "logs", label: "API & Webhooks", icon: <Webhook className="h-4 w-4" /> },
      ]}
    >
      {/* Pulsing Live Critical Banner */}
      {(flashAlert || activeAlerts.length > 0) && (
        <div className="tripwire-flash mb-6 flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-red-500/55 bg-red-500/16 p-5">
          <div className="flex items-center gap-4">
            <div className="relative flex h-10 w-10 items-center justify-center">
              <span className="radar-ping absolute inline-flex h-full w-full rounded-full bg-red-500/60" />
              <span className="relative inline-flex h-4 w-4 rounded-full bg-red-500" />
            </div>
            <div>
              <div className="text-sm font-bold uppercase tracking-wider text-red-200">
                Critical Tripwire Alert Active ({activeAlerts.length})
              </div>
              <div className="text-xs text-red-100/85">
                {flashAlert ||
                  `${activeAlerts[0]?.trigger_type} detected on ${activeAlerts[0]?.table_name} from ${activeAlerts[0]?.ip_address}`}
              </div>
            </div>
          </div>
          {activeAlerts[0] && (
            <button
              type="button"
              id="lock-session-banner-btn"
              onClick={() => void handleContain(activeAlerts[0].id)}
              className="inline-flex items-center gap-2 rounded-xl bg-red-500 px-4 py-2 text-xs font-bold text-white transition hover:bg-red-400"
            >
              <Lock className="h-3.5 w-3.5" />
              Lock Compromised Session
            </button>
          )}
        </div>
      )}

      {activeTab === "war-room" && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <GlassCard className="p-5">
              <div className="text-xs uppercase tracking-wider text-slate-400">Active Tripwires</div>
              <div className="mt-2 font-mono text-3xl font-bold text-red-400">
                {activeAlerts.length}
              </div>
            </GlassCard>
            <GlassCard className="p-5">
              <div className="text-xs uppercase tracking-wider text-slate-400">Canaries Armed</div>
              <div className="mt-2 font-mono text-3xl font-bold text-emerald-400">
                {decoys.filter((d) => d.status === "armed").length}
              </div>
            </GlassCard>
            <GlassCard className="p-5">
              <div className="text-xs uppercase tracking-wider text-slate-400">Contained Incidents</div>
              <div className="mt-2 font-mono text-3xl font-bold text-cyan-400">
                {tripwires.filter((t) => t.status === "contained").length}
              </div>
            </GlassCard>
            <GlassCard className="p-5">
              <div className="text-xs uppercase tracking-wider text-slate-400">Flagged Mules</div>
              <div className="mt-2 font-mono text-3xl font-bold text-amber-400">
                {muleData?.entries.length ?? 0}
              </div>
            </GlassCard>
          </div>

          <GlassCard className="p-6">
            <div className="flex items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 text-base font-semibold text-white">
                <Activity className="h-4 w-4 text-cyan-400" />
                Live Tripwire &amp; Duress Event Feed
              </h2>
              <StatusBadge tone={wsConnected ? "emerald" : "amber"}>
                {wsConnected ? "WebSocket Armed" : "Connecting..."}
              </StatusBadge>
            </div>

            <div className="mt-5 space-y-3">
              {tripwires.length === 0 ? (
                <div className="py-10 text-center text-sm text-slate-400">
                  All systems nominal. No tripwire events recorded yet.
                </div>
              ) : (
                tripwires.map((tw) => (
                  <div
                    key={tw.id}
                    className={`rounded-xl border p-4 ${
                      tw.status === "active"
                        ? "border-red-500/45 bg-red-500/10"
                        : "border-white/[0.08] bg-[#070B14]/70"
                    }`}
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <StatusBadge tone={tw.status === "active" ? "crimson" : "emerald"}>
                            {tw.status === "active" ? (
                              <>
                                <ShieldAlert className="h-3 w-3" /> ACTIVE
                              </>
                            ) : (
                              <>
                                <CheckCircle2 className="h-3 w-3" /> CONTAINED
                              </>
                            )}
                          </StatusBadge>
                          <span className="font-mono text-xs uppercase text-amber-300">
                            {tw.trigger_type}
                          </span>
                          <span className="text-xs font-semibold text-white">
                            {tw.decoy_name || "Canary Record"}
                          </span>
                        </div>
                        <div className="flex flex-wrap gap-x-5 gap-y-1 pt-1 font-mono text-xs text-slate-300">
                          <span>Staff: <strong className="text-white">{tw.staff_id}</strong></span>
                          <span>API Key: {tw.api_key_masked}</span>
                          <span>IP: <strong className="text-cyan-300">{tw.ip_address}</strong></span>
                          <span>Table: {tw.table_name}</span>
                          <span className="text-slate-500">{timeAgo(tw.created_at)}</span>
                        </div>
                        {tw.contained_by && (
                          <div className="text-[11px] text-emerald-300">
                            Locked &amp; contained by {tw.contained_by}
                          </div>
                        )}
                      </div>

                      {tw.status === "active" && (
                        <button
                          type="button"
                          onClick={() => void handleContain(tw.id)}
                          className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-red-500 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-red-400"
                        >
                          <Lock className="h-3.5 w-3.5" />
                          Lock Compromised Session
                        </button>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          </GlassCard>
        </div>
      )}

      {activeTab === "decoys" && (
        <div className="space-y-6">
          <GlassCard className="p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-white">
                  Generate Canary Decoy (Honeytoken)
                </h2>
                <p className="mt-1 text-xs text-slate-400">
                  Plant realistic fake Indian customer profiles inside non-core CRMs and vendor spreadsheets.
                </p>
              </div>
              {user.role === "bank_admin" && (
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      void downloadWithAuth(
                        "/api/v1/bank/decoys/export?format=csv",
                        "bank",
                        "canaryvault_decoys.csv"
                      )
                    }
                    className="inline-flex items-center gap-1.5 rounded-lg border border-white/12 bg-white/[0.05] px-3 py-2 text-xs font-semibold text-white hover:bg-white/[0.1]"
                  >
                    <Download className="h-3.5 w-3.5" />
                    Export CSV
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      void downloadWithAuth(
                        "/api/v1/bank/decoys/export?format=json",
                        "bank",
                        "canaryvault_decoys.json"
                      )
                    }
                    className="inline-flex items-center gap-1.5 rounded-lg border border-white/12 bg-white/[0.05] px-3 py-2 text-xs font-semibold text-white hover:bg-white/[0.1]"
                  >
                    <Download className="h-3.5 w-3.5" />
                    Export JSON
                  </button>
                </div>
              )}
            </div>

            {user.role === "bank_admin" && (
              <form onSubmit={handleCreateDecoy} className="mt-4 grid gap-3 sm:grid-cols-4">
                <input
                  value={decoyBank}
                  onChange={(e) => setDecoyBank(e.target.value)}
                  placeholder="Bank Name"
                  className="rounded-xl border border-white/10 bg-[#070B14] px-3 py-2.5 text-sm text-white"
                />
                <input
                  value={decoySystem}
                  onChange={(e) => setDecoySystem(e.target.value)}
                  placeholder="Target System"
                  className="rounded-xl border border-white/10 bg-[#070B14] px-3 py-2.5 text-sm text-white"
                />
                <input
                  value={decoyTable}
                  onChange={(e) => setDecoyTable(e.target.value)}
                  placeholder="Database Table"
                  className="rounded-xl border border-white/10 bg-[#070B14] px-3 py-2.5 font-mono text-sm text-white"
                />
                <button
                  type="submit"
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
                >
                  <Plus className="h-4 w-4" />
                  Plant Decoy
                </button>
              </form>
            )}
          </GlassCard>

          <GlassCard className="overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full min-w-[780px] text-left text-sm">
                <thead className="border-b border-white/[0.07] bg-white/[0.02] text-[11px] uppercase tracking-wider text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Decoy Identity</th>
                    <th className="px-4 py-3">Watermarked Email</th>
                    <th className="px-4 py-3">Account (Masked)</th>
                    <th className="px-4 py-3">System / Table</th>
                    <th className="px-4 py-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.06]">
                  {decoys.map((d) => (
                    <tr key={d.id} className="hover:bg-white/[0.02]">
                      <td className="px-4 py-3">
                        <div className="font-semibold text-white">{d.decoy_name}</div>
                        <div className="font-mono text-xs text-slate-400">{d.watermarked_phone}</div>
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-cyan-300">
                        {d.watermarked_email}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-slate-300">
                        {d.dummy_account_masked}
                      </td>
                      <td className="px-4 py-3">
                        <div className="text-xs text-white">{d.target_system}</div>
                        <div className="font-mono text-[11px] text-slate-500">{d.table_name}</div>
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge
                          tone={
                            d.status === "triggered"
                              ? "crimson"
                              : d.status === "contained"
                              ? "amber"
                              : "emerald"
                          }
                        >
                          {d.status.toUpperCase()}
                        </StatusBadge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </GlassCard>
        </div>
      )}

      {activeTab === "handshake" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <GlassCard className="p-6">
            <h2 className="text-base font-semibold text-white">Agent Handshake Console</h2>
            <p className="mt-1 text-xs text-slate-400">
              Generate a live 30-second rotating 6-digit HMAC-SHA256 pairing code pushed instantly to the citizen&rsquo;s Mobile App &amp; Web Vault.
            </p>
            <form onSubmit={handleTriggerHandshake} className="mt-5 space-y-4">
              <div>
                <label className="mb-1.5 block text-xs uppercase tracking-wider text-slate-400">
                  Registered Customer ID
                </label>
                <input
                  required
                  value={hsCustomerId}
                  onChange={(e) => setHsCustomerId(e.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 font-mono text-sm text-white"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-xs uppercase tracking-wider text-slate-400">
                  Reason for Call
                </label>
                <input
                  required
                  value={hsReason}
                  onChange={(e) => setHsReason(e.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 text-sm text-white"
                />
              </div>
              <button
                type="submit"
                id="trigger-handshake-btn"
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-cyan-500 px-4 py-3 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
              >
                <PhoneCall className="h-4 w-4" />
                Trigger Mutual Handshake
              </button>
            </form>

            {liveHandshake && (
              <div className="handshake-glow mt-6 flex items-center gap-5 rounded-2xl border border-cyan-500/40 bg-cyan-500/10 p-5">
                <CountdownRing secondsRemaining={hsSeconds} size={102} />
                <div>
                  <div className="text-xs font-semibold uppercase tracking-widest text-cyan-300">
                    Read to customer
                  </div>
                  <div className="mt-1 font-mono text-4xl font-bold tracking-[0.22em] text-white">
                    {liveHandshake.current_code}
                  </div>
                  <div className="mt-1 text-xs text-slate-300">
                    Target: {liveHandshake.bank_customer_id || hsCustomerId}
                  </div>
                </div>
              </div>
            )}
          </GlassCard>

          <GlassCard className="p-6">
            <h2 className="text-base font-semibold text-white">Recent Handshake Sessions</h2>
            <div className="mt-4 space-y-2.5">
              {handshakes.slice(0, 8).map((hs) => (
                <div
                  key={hs.id}
                  className="flex items-center justify-between rounded-xl border border-white/[0.07] bg-[#070B14]/70 px-4 py-3"
                >
                  <div>
                    <div className="font-mono text-sm font-semibold text-white">
                      {hs.current_code} ·{" "}
                      <span className="text-xs font-normal text-slate-400">
                        {hs.bank_customer_id}
                      </span>
                    </div>
                    <div className="text-xs text-slate-400">{hs.reason}</div>
                  </div>
                  <StatusBadge
                    tone={
                      hs.status === "verified"
                        ? "emerald"
                        : hs.status === "active"
                        ? "cyan"
                        : "slate"
                    }
                  >
                    {hs.status.toUpperCase()}
                  </StatusBadge>
                </div>
              ))}
            </div>
          </GlassCard>
        </div>
      )}

      {activeTab === "mule-intel" && muleData && (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-2">
            <GlassCard className="p-6">
              <h2 className="mb-4 text-base font-semibold text-white">
                Weekly Mule Detections vs Frozen Accounts
              </h2>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={muleData.weekly_trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                    <XAxis dataKey="day" stroke="#64748B" fontSize={12} />
                    <YAxis stroke="#64748B" fontSize={12} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0B1220",
                        border: "1px solid rgba(255,255,255,0.1)",
                        borderRadius: "10px",
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="flagged"
                      stroke="#F59E0B"
                      fill="rgba(245,158,11,0.18)"
                      strokeWidth={2}
                    />
                    <Area
                      type="monotone"
                      dataKey="frozen"
                      stroke="#10B981"
                      fill="rgba(16,185,129,0.16)"
                      strokeWidth={2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </GlassCard>

            <GlassCard className="p-6">
              <h2 className="mb-4 text-base font-semibold text-white">
                Scam Hotspots by Bank Consortium
              </h2>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={muleData.hotspots_by_bank}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                    <XAxis
                      dataKey="bank"
                      stroke="#64748B"
                      fontSize={10}
                      interval={0}
                      tickFormatter={(v: string) => v.replace(" Mahindra", "").replace(" Bank", "")}
                    />
                    <YAxis stroke="#64748B" fontSize={12} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0B1220",
                        border: "1px solid rgba(255,255,255,0.1)",
                        borderRadius: "10px",
                      }}
                    />
                    <Bar dataKey="reports" fill="#06B6D4" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </GlassCard>
          </div>

          <GlassCard className="overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full min-w-[740px] text-left text-sm">
                <thead className="border-b border-white/[0.07] bg-white/[0.02] text-[11px] uppercase tracking-wider text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Flagged Mule UPI ID</th>
                    <th className="px-4 py-3">Risk</th>
                    <th className="px-4 py-3">Category</th>
                    <th className="px-4 py-3">Primary Bank</th>
                    <th className="px-4 py-3">Banks Reporting</th>
                    <th className="px-4 py-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.06]">
                  {muleData.entries.map((entry) => (
                    <tr key={entry.id} className="hover:bg-white/[0.02]">
                      <td className="px-4 py-3 font-mono text-xs text-red-300">{entry.upi_id}</td>
                      <td className="px-4 py-3 font-mono text-xs font-bold text-white">
                        {entry.risk_score}/100
                      </td>
                      <td className="px-4 py-3 text-xs capitalize text-slate-300">
                        {entry.category.replace("_", " ")}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-300">{entry.primary_bank}</td>
                      <td className="px-4 py-3 font-mono text-xs text-cyan-300">
                        {entry.reporting_banks_count} banks ({entry.report_count} reports)
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge
                          tone={
                            entry.status === "frozen"
                              ? "emerald"
                              : entry.status === "flagged"
                              ? "crimson"
                              : "amber"
                          }
                        >
                          {entry.status.toUpperCase()}
                        </StatusBadge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </GlassCard>
        </div>
      )}

      {activeTab === "logs" && (
        <GlassCard className="overflow-hidden">
          <div className="border-b border-white/[0.07] px-5 py-4">
            <h2 className="text-base font-semibold text-white">
              Bank API Key &amp; Webhook Delivery Log
            </h2>
          </div>
          <div className="divide-y divide-white/[0.06]">
            {logs.map((log) => (
              <div
                key={log.id}
                className="flex flex-wrap items-center justify-between gap-2 px-5 py-3.5 text-xs hover:bg-white/[0.02]"
              >
                <div className="min-w-0 flex-1 space-y-0.5">
                  <div className="flex flex-wrap items-center gap-2 font-mono">
                    <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-bold text-cyan-300">
                      {log.method}
                    </span>
                    <span className="text-white">{log.endpoint}</span>
                    <span className="text-emerald-400">{log.status_code}</span>
                    <span className="text-slate-500">{log.latency_ms}ms</span>
                  </div>
                  <div className="text-slate-400">{log.payload_summary}</div>
                </div>
                <div className="font-mono text-[11px] text-slate-500">
                  {log.api_key_masked} · {timeAgo(log.created_at)}
                </div>
              </div>
            ))}
          </div>
        </GlassCard>
      )}
    </PortalShell>
  );
}
