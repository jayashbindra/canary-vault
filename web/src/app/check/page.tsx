import { SiteNavbar } from "@/components/layout/SiteNavbar";
import { Footer } from "@/components/layout/Footer";
import { ScamCheckerWidget } from "@/components/scam/ScamCheckerWidget";
import { GlassCard } from "@/components/ui/primitives";
import { Lock } from "lucide-react";

export default function CheckPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <SiteNavbar />
      <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-12 sm:px-6 lg:px-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
            Instant Scam &amp; Pre-Payment Checker
          </h1>
          <p className="mt-2.5 text-base text-slate-400">
            Verify a UPI ID, phone number, WhatsApp/SMS message, or banking website before you
            send money or click a link.
          </p>
        </div>

        <ScamCheckerWidget />

        <div className="mt-10 grid gap-4 sm:grid-cols-3">
          <GlassCard className="p-5">
            <div className="text-xs font-semibold uppercase tracking-widest text-emerald-400">
              75–100 · Green
            </div>
            <p className="mt-2 text-sm text-slate-300">
              Clean structure with no matches against bank mule feeds or community scam reports.
            </p>
          </GlassCard>
          <GlassCard className="p-5">
            <div className="text-xs font-semibold uppercase tracking-widest text-amber-400">
              45–74 · Yellow
            </div>
            <p className="mt-2 text-sm text-slate-300">
              Shortened links, uncommon PSP suffixes, or urgency wording — double-check first.
            </p>
          </GlassCard>
          <GlassCard className="p-5">
            <div className="text-xs font-semibold uppercase tracking-widest text-red-400">
              0–44 · Red
            </div>
            <p className="mt-2 text-sm text-slate-300">
              Reported mule account, lookalike banking clone, QR trap, or Digital Arrest coercion.
            </p>
          </GlassCard>
        </div>

        <div className="mt-6 flex items-center gap-2.5 rounded-xl border border-emerald-500/20 bg-emerald-500/8 px-4 py-3 text-xs text-emerald-200">
          <Lock className="h-4 w-4 shrink-0" />
          CanaryVault never asks for your UPI PIN, net-banking password, OTP, or Aadhaar/PAN files.
        </div>
      </main>
      <Footer />
    </div>
  );
}
