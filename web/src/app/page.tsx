"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  ArrowRight,
  Building2,
  KeyRound,
  Radar,
  ShieldCheck,
  UserCheck,
  Zap,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { PublicStats } from "@/lib/types";
import { SiteNavbar } from "@/components/layout/SiteNavbar";
import { Footer } from "@/components/layout/Footer";
import { ScamCheckerWidget } from "@/components/scam/ScamCheckerWidget";
import { GlassCard, formatINR } from "@/components/ui/primitives";

const DEFAULT_STATS: PublicStats = {
  total_scans: 15165,
  scams_blocked: 3362,
  estimated_inr_saved: 56970400,
  active_decoys: 5,
  leaks_caught: 14,
  verified_handshakes: 842,
};

export default function HomePage() {
  const [stats, setStats] = useState<PublicStats>(DEFAULT_STATS);

  useEffect(() => {
    apiFetch<PublicStats>("/api/v1/scam-check/stats")
      .then(setStats)
      .catch(() => {
        // graceful offline fallback stats
      });
  }, []);

  return (
    <div className="flex min-h-screen flex-col">
      <SiteNavbar />

      <main className="flex-1">
        {/* Hero with Instant Scam Checker above the fold */}
        <section className="mx-auto max-w-7xl px-4 pb-16 pt-12 sm:px-6 sm:pt-16 lg:px-8 lg:pt-20">
          <div className="mx-auto max-w-4xl text-center">
            <motion.h1
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35 }}
              className="text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-6xl lg:leading-[1.08]"
            >
              Stop banking scams before money moves — and catch insider breaches in milliseconds.
            </motion.h1>
            <motion.p
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, delay: 0.08 }}
              className="mx-auto mt-5 max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg"
            >
              CanaryVault connects citizens and banks on one real-time defense layer:
              instant UPI/SMS scam scoring, isolated bank aliases, 30-second mutual call
              verification, and self-defending Canary honeytokens.
            </motion.p>
          </div>

          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, delay: 0.14 }}
            className="mx-auto mt-9 max-w-3xl"
          >
            <ScamCheckerWidget compact />
          </motion.div>

          <div className="mx-auto mt-6 flex flex-wrap items-center justify-center gap-3">
            <Link
              href="/vault"
              className="inline-flex items-center gap-2 rounded-xl border border-white/12 bg-white/[0.05] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-white/[0.1]"
            >
              <UserCheck className="h-4 w-4 text-emerald-400" />
              Open User Vault
            </Link>
            <Link
              href="/bank"
              className="inline-flex items-center gap-2 rounded-xl border border-white/12 bg-white/[0.05] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-white/[0.1]"
            >
              <Building2 className="h-4 w-4 text-cyan-400" />
              Bank Security Portal
            </Link>
            <Link
              href="/demo"
              className="inline-flex items-center gap-2 rounded-xl border border-cyan-500/35 bg-cyan-500/12 px-4 py-2.5 text-sm font-semibold text-cyan-200 transition hover:bg-cyan-500/20"
            >
              <Zap className="h-4 w-4" />
              Launch Live Demo
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </section>

        {/* Live Metrics Strip */}
        <section className="border-y border-white/[0.07] bg-[#090E1A]/70">
          <div className="mx-auto grid max-w-7xl grid-cols-2 gap-6 px-4 py-10 sm:px-6 md:grid-cols-4 lg:px-8">
            <div>
              <div className="font-mono text-2xl font-bold text-white sm:text-3xl">
                {stats.total_scans.toLocaleString("en-IN")}
              </div>
              <div className="mt-1 text-xs font-medium uppercase tracking-wider text-slate-400">
                Scans Analyzed
              </div>
            </div>
            <div>
              <div className="font-mono text-2xl font-bold text-emerald-400 sm:text-3xl">
                {formatINR(stats.estimated_inr_saved)}
              </div>
              <div className="mt-1 text-xs font-medium uppercase tracking-wider text-slate-400">
                Estimated Loss Prevented
              </div>
            </div>
            <div>
              <div className="font-mono text-2xl font-bold text-cyan-400 sm:text-3xl">
                {stats.verified_handshakes.toLocaleString("en-IN")}
              </div>
              <div className="mt-1 text-xs font-medium uppercase tracking-wider text-slate-400">
                Mutual Handshakes
              </div>
            </div>
            <div>
              <div className="font-mono text-2xl font-bold text-amber-400 sm:text-3xl">
                {stats.active_decoys} Armed / {stats.leaks_caught} Caught
              </div>
              <div className="mt-1 text-xs font-medium uppercase tracking-wider text-slate-400">
                Canary Honeytokens
              </div>
            </div>
          </div>
        </section>

        {/* Dual-Sided Architecture Explainer */}
        <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <h2 className="text-3xl font-bold tracking-tight text-white">
              Two sides of the same fraud problem, solved together.
            </h2>
            <p className="mt-3 text-base text-slate-400">
              Scam messages succeed because citizens cannot tell real banks from impostors,
              and banks cannot see when vendor databases quietly leak.
            </p>
          </div>

          <div className="mt-10 grid gap-6 md:grid-cols-2">
            <GlassCard hover className="p-7">
              <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-500/12 text-emerald-400">
                <ShieldCheck className="h-6 w-6" />
              </div>
              <h3 className="mt-5 text-xl font-bold text-white">For Everyday People</h3>
              <ul className="mt-4 space-y-3 text-sm leading-relaxed text-slate-300">
                <li>• Pre-payment UPI, QR, SMS, and lookalike URL scoring in plain English.</li>
                <li>• Isolated bank email aliases (<span className="font-mono text-cyan-300">hdfc.loan.8x9@canaryvault.in</span>) that expose exactly who leaked your data with a 1-tap kill switch.</li>
                <li>• 30-second rotating Mutual Handshake code to prove a bank call is genuine.</li>
                <li>• Silent Duress Mode (Panic PIN) against &ldquo;digital arrest&rdquo; video coercion.</li>
              </ul>
              <div className="mt-6 flex flex-wrap gap-3">
                <Link href="/check" className="text-sm font-semibold text-emerald-400 hover:text-emerald-300">
                  Run Scam Check →
                </Link>
                <Link href="/vault" className="text-sm font-semibold text-slate-200 hover:text-white">
                  Open Vault →
                </Link>
              </div>
            </GlassCard>

            <GlassCard hover className="p-7">
              <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-cyan-500/12 text-cyan-400">
                <KeyRound className="h-6 w-6" />
              </div>
              <h3 className="mt-5 text-xl font-bold text-white">For Banks &amp; SOC Teams</h3>
              <ul className="mt-4 space-y-3 text-sm leading-relaxed text-slate-300">
                <li>• Watermarked Canary Decoy profiles planted inside CRMs, loan sheets, and vendor portals.</li>
                <li>• Real-time WebSocket Tripwire War Room firing the instant a decoy is queried, exported, or hit with a ₹1 probe.</li>
                <li>• Exact Staff ID, API key, IP address, and table with 1-click session containment.</li>
                <li>• Cross-bank mule UPI intelligence feeds and Agent Handshake verification console.</li>
              </ul>
              <div className="mt-6 flex flex-wrap gap-3">
                <Link href="/bank" className="text-sm font-semibold text-cyan-400 hover:text-cyan-300">
                  Open Bank War Room →
                </Link>
                <Link href="/demo" className="text-sm font-semibold text-slate-200 hover:text-white">
                  Trigger Live Attack →
                </Link>
              </div>
            </GlassCard>
          </div>

          <div className="mt-6 grid gap-6 md:grid-cols-2">
            <Link href="/radar" className="group">
              <GlassCard hover className="flex items-center justify-between p-6">
                <div className="flex items-center gap-4">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500/12 text-amber-400">
                    <Radar className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-semibold text-white">Live India Scam Radar</h3>
                    <p className="text-sm text-slate-400">
                      Track trending electricity bill SMS, fake IPO apps, and courier traps.
                    </p>
                  </div>
                </div>
                <ArrowRight className="h-5 w-5 text-slate-500 transition group-hover:translate-x-1 group-hover:text-white" />
              </GlassCard>
            </Link>

            <Link href="/report" className="group">
              <GlassCard hover className="flex items-center justify-between p-6">
                <div className="flex items-center gap-4">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-red-500/12 text-red-400">
                    <ShieldCheck className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-semibold text-white">Smart Evidence &amp; 1930 Builder</h3>
                    <p className="text-sm text-slate-400">
                      Route to Sanchar Saathi Chakshu or generate a printable 1930 Evidence Pack.
                    </p>
                  </div>
                </div>
                <ArrowRight className="h-5 w-5 text-slate-500 transition group-hover:translate-x-1 group-hover:text-white" />
              </GlassCard>
            </Link>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
