"use client";

import { useCallback, useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  CheckCircle2,
  Copy,
  Fingerprint,
  KeyRound,
  LayoutDashboard,
  MailCheck,
  PhoneCall,
  Plus,
  ShieldAlert,
  Trash2,
  Users,
  XCircle,
  Clock,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { clearSession, getStoredUser, getToken, saveSession } from "@/lib/auth";
import { useCanaryWebSocket, type WsEnvelope } from "@/lib/ws";
import type {
  AuthResponse,
  BankAlias,
  HandshakeSession,
  TimelineEvent,
  TrustedGuardian,
  UserProfile,
  VaultOverview,
} from "@/lib/types";
import { SiteNavbar } from "@/components/layout/SiteNavbar";
import { PortalShell } from "@/components/layout/PortalShell";
import {
  CountdownRing,
  GlassCard,
  SafetyGauge,
  StatusBadge,
  timeAgo,
} from "@/components/ui/primitives";

export default function VaultPage() {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [authReady, setAuthReady] = useState(false);
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState("overview");
  const [overview, setOverview] = useState<VaultOverview | null>(null);
  const [aliases, setAliases] = useState<BankAlias[]>([]);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [guardians, setGuardians] = useState<TrustedGuardian[]>([]);
  const [handshake, setHandshake] = useState<HandshakeSession | null>(null);
  const [hsSeconds, setHsSeconds] = useState(0);
  const [toast, setToast] = useState<{ tone: "red" | "cyan" | "emerald"; text: string } | null>(null);

  // Forms
  const [newBank, setNewBank] = useState("");
  const [newPurpose, setNewPurpose] = useState("Loan Application");
  const [gName, setGName] = useState("");
  const [gPhone, setGPhone] = useState("");
  const [gEmail, setGEmail] = useState("");
  const [gRel, setGRel] = useState("Parent");
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const showToast = useCallback((tone: "red" | "cyan" | "emerald", text: string) => {
    setToast({ tone, text });
    setTimeout(() => setToast(null), 5000);
  }, []);

  const refreshAll = useCallback(async () => {
    if (!getToken("citizen")) return;
    try {
      const [ov, al, tl, gd] = await Promise.all([
        apiFetch<VaultOverview>("/api/v1/vault/overview", { scope: "citizen" }),
        apiFetch<BankAlias[]>("/api/v1/aliases", { scope: "citizen" }),
        apiFetch<TimelineEvent[]>("/api/v1/vault/timeline", { scope: "citizen" }),
        apiFetch<TrustedGuardian[]>("/api/v1/guardians", { scope: "citizen" }),
      ]);
      setOverview(ov);
      setAliases(al);
      setTimeline(tl);
      setGuardians(gd);
      setHandshake(ov.active_handshake ?? null);
      setHsSeconds(ov.active_handshake?.seconds_remaining ?? 0);
    } catch {
      // leave previous state cleanly
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      const token = getToken("citizen");
      const stored = getStoredUser("citizen");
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

  // Smooth 1-second countdown for active Mutual Handshake
  useEffect(() => {
    if (!handshake || handshake.status !== "active" || hsSeconds <= 0) return;
    const t = setInterval(() => {
      setHsSeconds((prev) => {
        if (prev <= 1) {
          setHandshake(null);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(t);
  }, [handshake, hsSeconds]);

  const handleWsEvent = useCallback(
    (env: WsEnvelope) => {
      if (env.event === "HANDSHAKE_CODE" && env.data) {
        const hs = env.data as unknown as HandshakeSession;
        setHandshake(hs);
        setHsSeconds(hs.seconds_remaining || 30);
        showToast("cyan", `Live Bank Call Verification received: ${hs.current_code}`);
      } else if (env.event === "HANDSHAKE_VERIFIED") {
        setHandshake(null);
        setHsSeconds(0);
        showToast("emerald", "Mutual Bank Handshake verified!");
        void refreshAll();
      } else if (env.event === "ALIAS_LEAK_CONFIRMED" && env.data) {
        showToast(
          "red",
          `CONFIRMED LEAK on ${String(env.data.alias_email)} from ${String(env.data.leak_source)}!`
        );
        void refreshAll();
      } else if (
        env.event === "SAFETY_SCORE_UPDATED" ||
        env.event === "ALIAS_KILLED"
      ) {
        void refreshAll();
      }
    },
    [refreshAll, showToast]
  );

  const { connected: wsConnected } = useCanaryWebSocket(
    user ? `/ws/user/${user.id}` : null,
    handleWsEvent
  );

  const handleDemoLogin = async () => {
    setAuthLoading(true);
    setAuthError(null);
    try {
      const res = await apiFetch<AuthResponse>("/api/v1/auth/demo-login", {
        method: "POST",
        body: JSON.stringify({ role: "citizen" }),
      });
      saveSession("citizen", res.access_token, res.user);
      setUser(res.user);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Demo login failed.");
    } finally {
      setAuthLoading(false);
    }
  };

  const handlePasskeyLogin = async () => {
    setAuthLoading(true);
    setAuthError(null);
    try {
      const optResp = await apiFetch<{ options: { challenge: string } }>(
        "/api/v1/auth/passkey/login/options",
        {
          method: "POST",
          body: JSON.stringify({ email: "aarav.sharma@demo.canaryvault.in" }),
        }
      );
      const challenge = optResp.options.challenge;
      // Uses real WebAuthn challenge endpoint; simulated_demo allows login on non-HTTPS demo setups.
      const res = await apiFetch<AuthResponse>("/api/v1/auth/passkey/login/verify", {
        method: "POST",
        body: JSON.stringify({
          challenge,
          credential_id: "simulated_demo_passkey",
          simulated_demo: true,
        }),
      });
      saveSession("citizen", res.access_token, res.user);
      setUser(res.user);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Passkey login failed.");
    } finally {
      setAuthLoading(false);
    }
  };

  const handleCreateAlias = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newBank.trim()) return;
    try {
      const created = await apiFetch<BankAlias>("/api/v1/aliases", {
        method: "POST",
        scope: "citizen",
        body: JSON.stringify({ bank_or_vendor: newBank.trim(), purpose: newPurpose.trim() }),
      });
      setNewBank("");
      showToast("emerald", `Created isolated alias ${created.alias_email}`);
      void refreshAll();
    } catch (err) {
      showToast("red", err instanceof Error ? err.message : "Alias creation failed.");
    }
  };

  const handleKillAlias = async (alias: BankAlias) => {
    try {
      await apiFetch<BankAlias>(`/api/v1/aliases/${alias.id}/kill`, {
        method: "POST",
        scope: "citizen",
      });
      showToast("emerald", `Kill switch activated for ${alias.alias_email}.`);
      void refreshAll();
    } catch (err) {
      showToast("red", err instanceof Error ? err.message : "Could not kill alias.");
    }
  };

  const handleConfirmHandshake = async () => {
    if (!handshake) return;
    try {
      await apiFetch<HandshakeSession>(`/api/v1/handshakes/${handshake.id}/confirm`, {
        method: "POST",
        scope: "citizen",
      });
      setHandshake(null);
      showToast("emerald", "Bank call verified and logged in your timeline.");
      void refreshAll();
    } catch (err) {
      showToast("red", err instanceof Error ? err.message : "Verification failed.");
    }
  };

  const handleAddGuardian = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch<TrustedGuardian>("/api/v1/guardians", {
        method: "POST",
        scope: "citizen",
        body: JSON.stringify({
          name: gName.trim(),
          phone: gPhone.trim(),
          email: gEmail.trim(),
          relationship_label: gRel,
          is_primary: guardians.length === 0,
        }),
      });
      setGName("");
      setGPhone("");
      setGEmail("");
      showToast("emerald", "Trusted Family Guardian added.");
      void refreshAll();
    } catch (err) {
      showToast("red", err instanceof Error ? err.message : "Could not add guardian.");
    }
  };

  const handleDeleteGuardian = async (id: string) => {
    await apiFetch(`/api/v1/guardians/${id}`, { method: "DELETE", scope: "citizen" });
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
              <Fingerprint className="h-6 w-6" />
            </div>
            <h1 className="mt-5 text-2xl font-bold tracking-tight text-white">
              Citizen Privacy Vault
            </h1>
            <p className="mt-2 text-sm leading-relaxed text-slate-400">
              Phishing-resistant sign-in for isolated bank aliases, breach timelines,
              live mutual bank call verification, and Silent Duress guardian settings.
            </p>

            <div className="mt-6 space-y-3">
              <button
                type="button"
                id="vault-passkey-btn"
                disabled={authLoading}
                onClick={() => void handlePasskeyLogin()}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-cyan-500 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-60"
              >
                <KeyRound className="h-4 w-4" />
                Sign in with Passkey (WebAuthn Flow)
              </button>
              <button
                type="button"
                id="vault-demo-login-btn"
                disabled={authLoading}
                onClick={() => void handleDemoLogin()}
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-white/15 bg-white/[0.06] px-4 py-3 text-sm font-semibold text-white transition hover:bg-white/[0.12] disabled:opacity-60"
              >
                1-Click Demo Login — Aarav Sharma (CV-HDFC-10482)
              </button>
            </div>

            {authError && (
              <div className="mt-4 rounded-xl border border-red-500/35 bg-red-500/10 px-3 py-2 text-xs text-red-200">
                {authError}
              </div>
            )}

            <p className="mt-6 text-xs text-slate-500">
              Demo Passkey uses a real backend WebAuthn challenge with simulated local
              verification so it works without hardware authenticators. Zero banking PINs
              or passwords are ever requested.
            </p>
          </GlassCard>
        </main>
      </div>
    );
  }

  const leakedCount = aliases.filter((a) => a.status === "leaked").length;

  return (
    <PortalShell
      title="User Vault"
      subtitle={`Protected Citizen · ${user.bank_customer_id}`}
      wsConnected={wsConnected}
      userLabel={user.full_name}
      userMeta={user.bank_customer_id}
      onLogout={() => {
        clearSession("citizen");
        setUser(null);
      }}
      activeId={activeTab}
      onSelect={setActiveTab}
      items={[
        { id: "overview", label: "Overview", icon: <LayoutDashboard className="h-4 w-4" /> },
        {
          id: "aliases",
          label: "Bank Aliases",
          icon: <MailCheck className="h-4 w-4" />,
          badge: leakedCount,
        },
        { id: "timeline", label: "Timeline", icon: <Clock className="h-4 w-4" /> },
        { id: "guardians", label: "Family Guardian", icon: <Users className="h-4 w-4" /> },
      ]}
    >
      {toast && (
        <div
          className={`mb-5 flex items-center gap-2 rounded-xl border px-4 py-3 text-sm font-medium ${
            toast.tone === "red"
              ? "border-red-500/40 bg-red-500/15 text-red-200"
              : toast.tone === "cyan"
              ? "border-cyan-500/40 bg-cyan-500/15 text-cyan-200"
              : "border-emerald-500/35 bg-emerald-500/12 text-emerald-200"
          }`}
        >
          {toast.tone === "red" ? (
            <ShieldAlert className="h-4 w-4 shrink-0" />
          ) : (
            <CheckCircle2 className="h-4 w-4 shrink-0" />
          )}
          {toast.text}
        </div>
      )}

      {/* Live Mutual Handshake Banner (synced via WebSocket) */}
      {handshake && (
        <motion.div
          initial={{ opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          className="handshake-glow mb-6 rounded-2xl border border-cyan-500/40 bg-cyan-500/10 p-5"
        >
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-4">
              <CountdownRing secondsRemaining={hsSeconds} size={96} />
              <div>
                <StatusBadge tone="cyan">
                  <PhoneCall className="h-3 w-3" />
                  Verified Incoming Bank Call
                </StatusBadge>
                <div className="mt-2 font-mono text-4xl font-bold tracking-[0.25em] text-white">
                  {handshake.current_code}
                </div>
                <p className="mt-1 text-xs text-slate-300">
                  {handshake.bank_name} · {handshake.agent_name} ({handshake.agent_id}) ·{" "}
                  {handshake.department}
                </p>
                <p className="text-xs text-slate-400">Reason: {handshake.reason}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => void handleConfirmHandshake()}
              className="shrink-0 rounded-xl bg-emerald-500 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-emerald-400"
            >
              Code Matches — Confirm Call
            </button>
          </div>
        </motion.div>
      )}

      {/* Confirmed Leak Banner */}
      {leakedCount > 0 && (
        <div className="tripwire-flash mb-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-red-500/45 bg-red-500/14 p-4">
          <div className="flex items-center gap-3">
            <AlertTriangle className="h-5 w-5 shrink-0 text-red-400" />
            <div>
              <div className="text-sm font-bold text-red-200">
                CONFIRMED DATA LEAK ({leakedCount} alias compromised)
              </div>
              <div className="text-xs text-red-200/80">
                A scammer contacted an isolated bank alias. Review and trigger the 1-Tap Kill Switch.
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setActiveTab("aliases")}
            className="rounded-lg bg-red-500 px-3 py-1.5 text-xs font-semibold text-white hover:bg-red-400"
          >
            Inspect Alias
          </button>
        </div>
      )}

      {activeTab === "overview" && overview && (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-3">
            <GlassCard className="flex flex-col items-center justify-center p-7 text-center">
              <SafetyGauge score={overview.safety_score} />
              <div className="mt-4 flex items-center gap-2 text-xs text-slate-400">
                <span className="font-mono font-semibold text-cyan-300">
                  {overview.xp_points} XP
                </span>
                <span>·</span>
                <span className="font-mono font-semibold text-emerald-300">
                  {overview.streak_days}-day drill streak
                </span>
              </div>
            </GlassCard>

            <GlassCard className="p-6 lg:col-span-2">
              <h2 className="text-base font-semibold text-white">Security Hygiene Checklist</h2>
              <div className="mt-4 grid gap-3 sm:grid-cols-2">
                {overview.hygiene_checklist.map((item) => (
                  <div
                    key={item.id}
                    className={`rounded-xl border p-3.5 ${
                      item.completed
                        ? "border-emerald-500/25 bg-emerald-500/8"
                        : "border-white/[0.08] bg-white/[0.02]"
                    }`}
                  >
                    <div className="flex items-start gap-2.5">
                      {item.completed ? (
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                      ) : (
                        <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                      )}
                      <div>
                        <div className="text-xs font-semibold text-white">{item.label}</div>
                        <div className="mt-0.5 text-[11px] text-slate-400">
                          {item.action_hint}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </GlassCard>
          </div>

          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <GlassCard className="p-5">
              <div className="text-xs uppercase tracking-wider text-slate-400">Active Aliases</div>
              <div className="mt-2 font-mono text-3xl font-bold text-white">
                {overview.active_aliases}
              </div>
            </GlassCard>
            <GlassCard className="p-5">
              <div className="text-xs uppercase tracking-wider text-slate-400">Leaked Aliases</div>
              <div className="mt-2 font-mono text-3xl font-bold text-red-400">
                {overview.leaked_aliases}
              </div>
            </GlassCard>
            <GlassCard className="p-5">
              <div className="text-xs uppercase tracking-wider text-slate-400">Scam Checks</div>
              <div className="mt-2 font-mono text-3xl font-bold text-cyan-400">
                {overview.total_scam_checks}
              </div>
            </GlassCard>
            <GlassCard className="p-5">
              <div className="text-xs uppercase tracking-wider text-slate-400">Guardians</div>
              <div className="mt-2 font-mono text-3xl font-bold text-emerald-400">
                {overview.guardians_count}
              </div>
            </GlassCard>
          </div>

          {!handshake && (
            <GlassCard className="flex flex-wrap items-center justify-between gap-3 border-amber-500/20 p-5">
              <div className="flex items-center gap-3">
                <PhoneCall className="h-5 w-5 text-amber-400" />
                <div>
                  <div className="text-sm font-semibold text-white">
                    No active verified bank call right now
                  </div>
                  <div className="text-xs text-slate-400">
                    If someone calls claiming to be your bank without a live 30-second code here, hang up!
                  </div>
                </div>
              </div>
            </GlassCard>
          )}
        </div>
      )}

      {activeTab === "aliases" && (
        <div className="space-y-6">
          <GlassCard className="p-6">
            <h2 className="text-base font-semibold text-white">Generate Isolated Bank Alias</h2>
            <p className="mt-1 text-xs text-slate-400">
              Give each bank or loan app its own unique email so any future spam immediately reveals who leaked it.
            </p>
            <form onSubmit={handleCreateAlias} className="mt-4 flex flex-col gap-3 sm:flex-row">
              <input
                required
                type="text"
                value={newBank}
                onChange={(e) => setNewBank(e.target.value)}
                placeholder="Bank / App (e.g., Kotak Bank, Cred)"
                className="flex-1 rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-cyan-500/50 focus:outline-none"
              />
              <input
                required
                type="text"
                value={newPurpose}
                onChange={(e) => setNewPurpose(e.target.value)}
                placeholder="Purpose (e.g., Credit Card)"
                className="flex-1 rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-cyan-500/50 focus:outline-none"
              />
              <button
                type="submit"
                id="generate-alias-btn"
                className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
              >
                <Plus className="h-4 w-4" />
                Generate Bank Alias
              </button>
            </form>
          </GlassCard>

          <div className="grid gap-4 md:grid-cols-2">
            {aliases.map((alias) => (
              <GlassCard
                key={alias.id}
                className={`p-5 ${
                  alias.status === "leaked" ? "border-red-500/50 bg-red-500/8" : ""
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-sm font-semibold text-white">{alias.bank_or_vendor}</div>
                    <div className="text-xs text-slate-400">{alias.purpose}</div>
                  </div>
                  <StatusBadge
                    tone={
                      alias.status === "leaked"
                        ? "crimson"
                        : alias.status === "killed"
                        ? "slate"
                        : "emerald"
                    }
                  >
                    {alias.status === "leaked"
                      ? "CONFIRMED LEAK"
                      : alias.status.toUpperCase()}
                  </StatusBadge>
                </div>

                <div className="mt-3 flex items-center justify-between gap-2 rounded-xl bg-[#070B14] px-3 py-2">
                  <span className="truncate font-mono text-xs text-cyan-300">
                    {alias.alias_email}
                  </span>
                  <button
                    type="button"
                    onClick={() => {
                      void navigator.clipboard?.writeText(alias.alias_email);
                      setCopiedId(alias.id);
                      setTimeout(() => setCopiedId(null), 1500);
                    }}
                    className="shrink-0 text-slate-400 hover:text-white"
                    aria-label="Copy alias"
                  >
                    {copiedId === alias.id ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                    ) : (
                      <Copy className="h-4 w-4" />
                    )}
                  </button>
                </div>

                {alias.leak_source && (
                  <p className="mt-2 text-xs font-medium text-red-300">
                    Leak traced directly to: {alias.leak_source}
                  </p>
                )}

                <div className="mt-4 flex items-center justify-between border-t border-white/[0.07] pt-3">
                  <span className="font-mono text-xs text-slate-400">
                    {alias.forwarded_count} forwarded
                  </span>
                  {alias.status !== "killed" && (
                    <button
                      type="button"
                      onClick={() => void handleKillAlias(alias)}
                      className="inline-flex items-center gap-1 rounded-lg border border-red-500/35 bg-red-500/15 px-3 py-1.5 text-xs font-semibold text-red-200 transition hover:bg-red-500/28"
                    >
                      1-Tap Kill Switch
                    </button>
                  )}
                </div>
              </GlassCard>
            ))}
          </div>
        </div>
      )}

      {activeTab === "timeline" && (
        <GlassCard className="p-6">
          <h2 className="text-base font-semibold text-white">Breach &amp; Security Timeline</h2>
          <div className="mt-5 space-y-4">
            {timeline.map((ev) => (
              <div
                key={ev.id}
                className="flex items-start gap-3 border-l-2 border-white/10 pl-4"
              >
                <span
                  className={`mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ${
                    ev.severity === "critical"
                      ? "bg-red-500"
                      : ev.severity === "caution"
                      ? "bg-amber-400"
                      : ev.severity === "safe"
                      ? "bg-emerald-400"
                      : "bg-cyan-400"
                  }`}
                />
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-white">{ev.title}</span>
                    <span className="font-mono text-xs text-slate-500">
                      {timeAgo(ev.created_at)}
                    </span>
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-400">{ev.description}</p>
                </div>
              </div>
            ))}
          </div>
        </GlassCard>
      )}

      {activeTab === "guardians" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <GlassCard className="p-6">
            <h2 className="text-base font-semibold text-white">Trusted Family Guardians</h2>
            <p className="mt-1 text-xs text-slate-400">
              Receive silent high-priority alerts if you enter your Panic PIN during a Digital Arrest video call.
            </p>
            <div className="mt-4 space-y-3">
              {guardians.map((g) => (
                <div
                  key={g.id}
                  className="flex items-center justify-between rounded-xl border border-white/[0.08] bg-[#070B14]/70 p-4"
                >
                  <div>
                    <div className="text-sm font-semibold text-white">
                      {g.name}{" "}
                      <span className="text-xs font-normal text-slate-400">
                        ({g.relationship_label})
                      </span>
                    </div>
                    <div className="mt-0.5 font-mono text-xs text-cyan-300">{g.phone}</div>
                    <div className="text-xs text-slate-400">{g.email}</div>
                  </div>
                  <button
                    type="button"
                    onClick={() => void handleDeleteGuardian(g.id)}
                    className="rounded-lg p-2 text-slate-400 hover:bg-red-500/15 hover:text-red-300"
                    aria-label="Remove guardian"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>
          </GlassCard>

          <GlassCard className="p-6">
            <h2 className="text-base font-semibold text-white">Add Family Guardian</h2>
            <form onSubmit={handleAddGuardian} className="mt-4 space-y-3">
              <input
                required
                type="text"
                value={gName}
                onChange={(e) => setGName(e.target.value)}
                placeholder="Full Name"
                className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 text-sm text-white"
              />
              <input
                required
                type="text"
                value={gPhone}
                onChange={(e) => setGPhone(e.target.value)}
                placeholder="Phone (+91-98XXXXXXXX)"
                className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 font-mono text-sm text-white"
              />
              <input
                required
                type="email"
                value={gEmail}
                onChange={(e) => setGEmail(e.target.value)}
                placeholder="Email address"
                className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 text-sm text-white"
              />
              <input
                type="text"
                value={gRel}
                onChange={(e) => setGRel(e.target.value)}
                placeholder="Relationship (Mother, Spouse, Sibling)"
                className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 text-sm text-white"
              />
              <button
                type="submit"
                className="w-full rounded-xl bg-emerald-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-emerald-400"
              >
                Save Trusted Guardian
              </button>
            </form>
          </GlassCard>
        </div>
      )}
    </PortalShell>
  );
}
