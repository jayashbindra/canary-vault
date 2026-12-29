"use client";

import { useState } from "react";
import { Globe, Loader2, MessageSquareWarning, Search, Smartphone } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { ScamCheckResult, ScamInputType } from "@/lib/types";
import { TrustScoreCard } from "@/components/scam/TrustScoreCard";

const TABS: Array<{ id: ScamInputType; label: string; placeholder: string; samples: string[] }> = [
  {
    id: "upi",
    label: "UPI ID / Phone",
    placeholder: "e.g., kyc.help.hdfc99@okaxis or +91-9834120911",
    samples: ["kyc.help.hdfc99@okaxis", "olx.refund.help@ybl", "aarav.sharma@okhdfcbank"],
  },
  {
    id: "sms",
    label: "SMS / WhatsApp",
    placeholder: "Paste suspicious message claiming power cut, KYC expiry, or Digital Arrest...",
    samples: [
      "CBI Officer alert: Your parcel has illegal items. You are under Digital Arrest. Transfer within 2 hours or face arrest.",
      "Dear Consumer, electricity power will be cut tonight at 9:30 PM. Call 9834120911 immediately.",
    ],
  },
  {
    id: "url",
    label: "Website URL",
    placeholder: "e.g., http://sbi-kyc-update.xyz/login",
    samples: ["http://sbi-kyc-update.xyz/login", "https://www.hdfcbank.com", "https://hdfc-reward-claim.top"],
  },
];

export function ScamCheckerWidget({ compact = false }: { compact?: boolean }) {
  const [tab, setTab] = useState<ScamInputType>("upi");
  const [value, setValue] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScamCheckResult | null>(null);

  const activeTab = TABS.find((t) => t.id === tab) ?? TABS[0];

  const runCheck = async (overrideValue?: string, overrideType?: ScamInputType) => {
    const query = (overrideValue ?? value).trim();
    const type = overrideType ?? tab;
    if (query.length < 3) {
      setError("Enter at least 3 characters to analyze.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<ScamCheckResult>("/api/v1/scam-check", {
        method: "POST",
        body: JSON.stringify({ input_type: type, value: query }),
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reach CanaryVault API.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="w-full space-y-5">
      <div className="glass-panel rounded-2xl p-2 sm:p-3">
        <div className="mb-2 flex flex-wrap gap-1.5 border-b border-white/[0.07] pb-2">
          {TABS.map((item) => {
            const Icon =
              item.id === "upi" ? Smartphone : item.id === "sms" ? MessageSquareWarning : Globe;
            const selected = tab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                id={`checker-tab-${item.id}`}
                onClick={() => {
                  setTab(item.id);
                  setError(null);
                }}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition sm:text-sm ${
                  selected
                    ? "bg-cyan-500/18 text-cyan-200"
                    : "text-slate-400 hover:bg-white/[0.04] hover:text-slate-200"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {item.label}
              </button>
            );
          })}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void runCheck();
          }}
          className="flex flex-col gap-2 sm:flex-row sm:items-stretch"
        >
          {tab === "sms" && !compact ? (
            <textarea
              id="scam-check-input"
              rows={3}
              value={value}
              onChange={(e) => setValue(e.target.value)}
              placeholder={activeTab.placeholder}
              className="w-full resize-none rounded-xl border border-white/[0.08] bg-[#070B14]/80 px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:border-cyan-500/50 focus:outline-none"
            />
          ) : (
            <input
              id="scam-check-input"
              type="text"
              value={value}
              onChange={(e) => setValue(e.target.value)}
              placeholder={activeTab.placeholder}
              className="w-full rounded-xl border border-white/[0.08] bg-[#070B14]/80 px-4 py-3 font-mono text-sm text-white placeholder:font-sans placeholder:text-slate-500 focus:border-cyan-500/50 focus:outline-none"
            />
          )}
          <button
            type="submit"
            id="scam-check-submit"
            disabled={loading}
            className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-cyan-500 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-60"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            Scan Now
          </button>
        </form>

        <div className="mt-2.5 flex flex-wrap items-center gap-2 px-1">
          <span className="text-[11px] font-medium text-slate-500">Try sample:</span>
          {activeTab.samples.map((sample, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => {
                setValue(sample);
                void runCheck(sample, tab);
              }}
              className="max-w-[230px] truncate rounded-md bg-white/[0.04] px-2 py-1 font-mono text-[11px] text-slate-300 transition hover:bg-white/[0.09] hover:text-white"
            >
              {sample}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-200">
          {error}
        </div>
      )}

      {result && <TrustScoreCard result={result} />}
    </div>
  );
}
