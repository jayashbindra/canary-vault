"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Flame, MapPin, Search, ShieldAlert } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { ScamReport } from "@/lib/types";
import { SiteNavbar } from "@/components/layout/SiteNavbar";
import { Footer } from "@/components/layout/Footer";
import { GlassCard, StatusBadge, timeAgo } from "@/components/ui/primitives";

const CATEGORIES = [
  { id: "all", label: "All Scams" },
  { id: "digital_arrest", label: "Digital Arrest" },
  { id: "electricity", label: "Electricity Bill" },
  { id: "kyc", label: "Fake KYC" },
  { id: "ipo", label: "Fake IPO" },
  { id: "qr", label: "QR Collect Trap" },
  { id: "courier", label: "Courier / Customs" },
  { id: "job", label: "Telegram Jobs" },
];

export default function RadarPage() {
  const [category, setCategory] = useState("all");
  const [query, setQuery] = useState("");
  const [reports, setReports] = useState<ScamReport[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    const params = new URLSearchParams();
    if (category !== "all") params.set("category", category);
    if (query.trim()) params.set("q", query.trim());

    const run = async () => {
      try {
        const data = await apiFetch<ScamReport[]>(`/api/v1/radar?${params.toString()}`);
        if (active) setReports(data);
      } catch {
        if (active) setReports([]);
      } finally {
        if (active) setLoading(false);
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, [category, query]);

  return (
    <div className="flex min-h-screen flex-col">
      <SiteNavbar />
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-12 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
              Live India Scam Radar
            </h1>
            <p className="mt-2 text-base text-slate-400">
              Crowdsourced scam campaigns, mule identifiers, and regional fraud alerts across India.
            </p>
          </div>
          <Link
            href="/report"
            className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-red-500/18 px-4 py-2.5 text-sm font-semibold text-red-200 transition hover:bg-red-500/28"
          >
            <ShieldAlert className="h-4 w-4" />
            Report a Scam
          </Link>
        </div>

        <div className="mt-8 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap gap-2">
            {CATEGORIES.map((c) => (
              <button
                key={c.id}
                type="button"
                onClick={() => setCategory(c.id)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${
                  category === c.id
                    ? "border-cyan-500/40 bg-cyan-500/16 text-cyan-200"
                    : "border-white/[0.08] bg-white/[0.03] text-slate-300 hover:bg-white/[0.07]"
                }`}
              >
                {c.label}
              </button>
            ))}
          </div>

          <div className="relative w-full lg:w-72">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search UPI, city, or keyword..."
              className="w-full rounded-xl border border-white/[0.08] bg-[#0B1220] py-2 pl-9 pr-3 text-sm text-white placeholder:text-slate-500 focus:border-cyan-500/50 focus:outline-none"
            />
          </div>
        </div>

        {loading ? (
          <div className="mt-8 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <div key={i} className="glass-panel h-48 animate-pulse rounded-2xl" />
            ))}
          </div>
        ) : reports.length === 0 ? (
          <GlassCard className="mt-8 p-10 text-center text-slate-400">
            No scam reports match your current filter.
          </GlassCard>
        ) : (
          <div className="mt-8 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
            {reports.map((report) => (
              <GlassCard key={report.id} hover className="flex flex-col justify-between p-5">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <StatusBadge tone={report.money_lost ? "crimson" : "amber"}>
                      <Flame className="h-3 w-3" />
                      {report.category.replace("_", " ").toUpperCase()}
                    </StatusBadge>
                    <span className="font-mono text-xs font-semibold text-white">
                      {report.report_count} reports
                    </span>
                  </div>
                  <h2 className="mt-3 text-base font-semibold leading-snug text-white">
                    {report.title}
                  </h2>
                  <p className="mt-2 text-sm leading-relaxed text-slate-400">
                    {report.description}
                  </p>
                </div>

                <div className="mt-4 space-y-2 border-t border-white/[0.07] pt-3">
                  <div className="truncate rounded-lg bg-[#070B14] px-2.5 py-1.5 font-mono text-xs text-red-300">
                    {report.scammer_identifier}
                  </div>
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span className="inline-flex items-center gap-1">
                      <MapPin className="h-3.5 w-3.5" />
                      {report.region}
                    </span>
                    <span>{timeAgo(report.created_at)}</span>
                  </div>
                </div>
              </GlassCard>
            ))}
          </div>
        )}
      </main>
      <Footer />
    </div>
  );
}
