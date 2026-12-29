"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { AlertTriangle, CheckCircle2, FileWarning, ShieldAlert } from "lucide-react";
import type { ScamCheckResult } from "@/lib/types";
import { GlassCard, StatusBadge } from "@/components/ui/primitives";

export function TrustScoreCard({ result }: { result: ScamCheckResult }) {
  const tone =
    result.risk_level === "green"
      ? "emerald"
      : result.risk_level === "yellow"
      ? "amber"
      : "crimson";

  const Icon =
    result.risk_level === "green"
      ? CheckCircle2
      : result.risk_level === "yellow"
      ? AlertTriangle
      : ShieldAlert;

  const scoreColor =
    result.risk_level === "green"
      ? "text-emerald-400"
      : result.risk_level === "yellow"
      ? "text-amber-400"
      : "text-red-400";

  const barColor =
    result.risk_level === "green"
      ? "bg-emerald-500"
      : result.risk_level === "yellow"
      ? "bg-amber-500"
      : "bg-red-500";

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      <GlassCard className="p-6">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2.5">
              <StatusBadge tone={tone}>
                <Icon className="h-3.5 w-3.5" />
                {result.risk_level === "green"
                  ? "SAFE"
                  : result.risk_level === "yellow"
                  ? "CAUTION"
                  : "HIGH RISK"}
              </StatusBadge>
              <span className="rounded-md bg-white/[0.06] px-2 py-0.5 font-mono text-[11px] uppercase text-slate-300">
                {result.input_type}
              </span>
              {result.category !== "general" && (
                <span className="text-xs font-medium text-slate-400">
                  Pattern: {result.category.replace("_", " ")}
                </span>
              )}
            </div>
            <h3 className="mt-3 text-lg font-semibold text-white">{result.verdict}</h3>
            <p className="mt-1 break-all font-mono text-xs text-slate-400">
              {result.input_value_masked}
            </p>
          </div>

          <div className="flex shrink-0 flex-col items-start sm:items-end">
            <span className="text-[11px] font-medium uppercase tracking-widest text-slate-400">
              Trust Score
            </span>
            <div className="flex items-baseline gap-1">
              <span className={`font-mono text-4xl font-bold ${scoreColor}`}>
                {result.trust_score}
              </span>
              <span className="font-mono text-sm text-slate-500">/100</span>
            </div>
          </div>
        </div>

        <div className="mt-4 h-2 w-full overflow-hidden rounded-full bg-white/[0.06]">
          <div
            className={`h-full rounded-full transition-all duration-700 ${barColor}`}
            style={{ width: `${result.trust_score}%` }}
          />
        </div>

        <div className="mt-6 grid gap-5 md:grid-cols-2">
          <div>
            <h4 className="text-xs font-semibold uppercase tracking-widest text-slate-400">
              Why we flagged this
            </h4>
            <ul className="mt-2.5 space-y-2">
              {result.reasons.map((r, i) => (
                <li key={i} className="flex items-start gap-2 text-sm text-slate-200">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-slate-400" />
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-widest text-slate-400">
              Recommended action
            </h4>
            <ul className="mt-2.5 space-y-2">
              {result.recommendations.map((rec, i) => (
                <li key={i} className="flex items-start gap-2 text-sm text-slate-300">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-cyan-400" />
                  <span>{rec}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {result.risk_level !== "green" && (
          <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-white/[0.07] pt-4">
            <span className="text-xs text-slate-400">
              {result.report_count_match > 0
                ? `Cross-matched with ${result.report_count_match} community & bank intelligence records.`
                : "Help protect others by submitting this indicator to India Scam Radar."}
            </span>
            <Link
              href={`/report?identifier=${encodeURIComponent(result.input_value_masked)}&category=${encodeURIComponent(result.category)}`}
              className="inline-flex items-center gap-1.5 rounded-lg bg-red-500/15 px-3 py-1.5 text-xs font-semibold text-red-300 transition hover:bg-red-500/25"
            >
              <FileWarning className="h-3.5 w-3.5" />
              Build 1930 / Chakshu Report
            </Link>
          </div>
        )}
      </GlassCard>
    </motion.div>
  );
}
