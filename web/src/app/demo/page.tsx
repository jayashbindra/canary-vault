"use client";

import Link from "next/link";
import { useState } from "react";
import {
  AlertTriangle,
  ExternalLink,
  Loader2,
  PhoneCall,
  RotateCcw,
  ShieldAlert,
  Terminal,
  Zap,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { DemoSimulationResult } from "@/lib/types";
import { SiteNavbar } from "@/components/layout/SiteNavbar";
import { Footer } from "@/components/layout/Footer";
import { GlassCard, StatusBadge } from "@/components/ui/primitives";

interface TraceItem {
  id: string;
  time: string;
  scenario: string;
  summary: string;
  details: Record<string, unknown>;
}

export default function DemoSimulatorPage() {
  const [busy, setBusy] = useState<string | null>(null);
  const [trace, setTrace] = useState<TraceItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  const runScenario = async (key: string, endpoint: string) => {
    setBusy(key);
    setError(null);
    try {
      const res = await apiFetch<DemoSimulationResult>(endpoint, { method: "POST" });
      setTrace((prev) => [
        {
          id: `${res.event_id}-${Date.now()}`,
          time: new Date().toLocaleTimeString("en-IN"),
          scenario: res.scenario,
          summary: res.summary,
          details: res.details,
        },
        ...prev,
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation failed.");
    } finally {
      setBusy(null);
    }
  };

  const resetDemo = async () => {
    setBusy("reset");
    setError(null);
    try {
      await apiFetch("/api/v1/demo/reset", { method: "POST" });
      setTrace((prev) => [
        {
          id: `reset-${Date.now()}`,
          time: new Date().toLocaleTimeString("en-IN"),
          scenario: "reset",
          summary: "Demo state reset cleanly — all canary decoys armed and active leaks cleared.",
          details: {},
        },
        ...prev,
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed.");
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="flex min-h-screen flex-col">
      <SiteNavbar />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-12 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
              Live Attack vs. Defense Simulator
            </h1>
            <p className="mt-2 max-w-2xl text-base text-slate-400">
              Open <strong className="text-white">/bank</strong> and{" "}
              <strong className="text-white">/vault</strong> in side-by-side tabs (or on the
              Flutter app), then trigger any scenario below to watch real-time WebSocket defense
              in action.
            </p>
          </div>
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => void resetDemo()}
            className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl border border-white/15 bg-white/[0.05] px-4 py-2.5 text-sm font-semibold text-slate-200 hover:bg-white/[0.1] disabled:opacity-50"
          >
            <RotateCcw className="h-4 w-4" />
            Reset Demo State
          </button>
        </div>

        <div className="mt-6 flex flex-wrap gap-3">
          <Link
            href="/bank"
            target="_blank"
            className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/12 px-3.5 py-2 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/20"
          >
            Open Bank War Room Tab <ExternalLink className="h-3.5 w-3.5" />
          </Link>
          <Link
            href="/vault"
            target="_blank"
            className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/30 bg-emerald-500/12 px-3.5 py-2 text-xs font-semibold text-emerald-200 hover:bg-emerald-500/20"
          >
            Open Citizen Vault Tab <ExternalLink className="h-3.5 w-3.5" />
          </Link>
        </div>

        {error && (
          <div className="mt-6 rounded-xl border border-red-500/35 bg-red-500/10 px-4 py-3 text-sm text-red-200">
            {error}
          </div>
        )}

        <div className="mt-8 grid gap-6 md:grid-cols-3">
          <GlassCard hover className="flex flex-col justify-between p-6">
            <div>
              <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-red-500/15 text-red-400">
                <ShieldAlert className="h-6 w-6" />
              </div>
              <h2 className="mt-4 text-lg font-bold text-white">
                1. Bank Insider Breach
              </h2>
              <p className="mt-2 text-sm text-slate-400">
                Fires a silent ₹1 penny-drop test transfer against an armed Canary Decoy record,
                instantly flashing the Bank War Room via WebSocket.
              </p>
            </div>
            <button
              type="button"
              id="sim-insider-btn"
              disabled={busy !== null}
              onClick={() =>
                void runScenario("insider", "/api/v1/demo/simulate/insider-breach")
              }
              className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-red-500 px-4 py-3 text-sm font-semibold text-white transition hover:bg-red-400 disabled:opacity-60"
            >
              {busy === "insider" ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Zap className="h-4 w-4" />
              )}
              Simulate ₹1 Canary Breach
            </button>
          </GlassCard>

          <GlassCard hover className="flex flex-col justify-between p-6">
            <div>
              <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-amber-500/15 text-amber-400">
                <AlertTriangle className="h-6 w-6" />
              </div>
              <h2 className="mt-4 text-lg font-bold text-white">
                2. Leaked Alias Scam Call
              </h2>
              <p className="mt-2 text-sm text-slate-400">
                Proves a third-party breach by contacting one of Aarav&rsquo;s isolated bank aliases,
                triggering CONFIRMED LEAK on Web Vault &amp; Mobile.
              </p>
            </div>
            <button
              type="button"
              id="sim-leak-btn"
              disabled={busy !== null}
              onClick={() =>
                void runScenario("leak", "/api/v1/demo/simulate/alias-leak")
              }
              className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-amber-500 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-amber-400 disabled:opacity-60"
            >
              {busy === "leak" ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Zap className="h-4 w-4" />
              )}
              Simulate Leaked Alias Call
            </button>
          </GlassCard>

          <GlassCard hover className="flex flex-col justify-between p-6">
            <div>
              <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-cyan-500/15 text-cyan-400">
                <PhoneCall className="h-6 w-6" />
              </div>
              <h2 className="mt-4 text-lg font-bold text-white">
                3. Verified Bank Agent Call
              </h2>
              <p className="mt-2 text-sm text-slate-400">
                Generates a live 30-second HMAC-SHA256 6-digit pairing code synced simultaneously
                across Bank Console, Web Vault, and Flutter App.
              </p>
            </div>
            <button
              type="button"
              id="sim-call-btn"
              disabled={busy !== null}
              onClick={() =>
                void runScenario("call", "/api/v1/demo/simulate/bank-call")
              }
              className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-cyan-500 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-60"
            >
              {busy === "call" ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Zap className="h-4 w-4" />
              )}
              Simulate Verified Bank Call
            </button>
          </GlassCard>
        </div>

        <GlassCard className="mt-8 p-6">
          <h2 className="flex items-center gap-2 text-base font-semibold text-white">
            <Terminal className="h-4 w-4 text-cyan-400" />
            Live Simulation Dispatch Trace
          </h2>
          {trace.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">
              Click any scenario above to fire real backend events over REST &amp; WebSockets.
            </p>
          ) : (
            <div className="mt-4 space-y-3">
              {trace.map((item) => (
                <div
                  key={item.id}
                  className="rounded-xl border border-white/[0.08] bg-[#070B14]/80 p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <StatusBadge
                      tone={
                        item.scenario === "insider_breach"
                          ? "crimson"
                          : item.scenario === "alias_leak"
                          ? "amber"
                          : item.scenario === "bank_call"
                          ? "cyan"
                          : "emerald"
                      }
                    >
                      {item.scenario.toUpperCase()}
                    </StatusBadge>
                    <span className="font-mono text-xs text-slate-500">{item.time}</span>
                  </div>
                  <p className="mt-2 text-sm font-medium text-white">{item.summary}</p>
                  {Object.keys(item.details).length > 0 && (
                    <pre className="mt-2 overflow-x-auto rounded-lg bg-black/40 p-3 font-mono text-[11px] text-cyan-200">
                      {JSON.stringify(item.details, null, 2)}
                    </pre>
                  )}
                </div>
              ))}
            </div>
          )}
        </GlassCard>
      </main>
      <Footer />
    </div>
  );
}
