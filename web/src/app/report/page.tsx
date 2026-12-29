"use client";

import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  CheckCircle2,
  ExternalLink,
  FileWarning,
  Loader2,
  Lock,
  Printer,
  ShieldAlert,
  Upload,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { EvidencePack, ScamReportCreateResponse } from "@/lib/types";
import { SiteNavbar } from "@/components/layout/SiteNavbar";
import { Footer } from "@/components/layout/Footer";
import { GlassCard, StatusBadge, formatINR } from "@/components/ui/primitives";

function ReportBuilderContent() {
  const params = useSearchParams();
  const [moneyLost, setMoneyLost] = useState<boolean | null>(null);
  const [category, setCategory] = useState(params.get("category") || "kyc");
  const [title, setTitle] = useState("");
  const [identifier, setIdentifier] = useState(params.get("identifier") || "");
  const [description, setDescription] = useState("");
  const [amountInr, setAmountInr] = useState("");
  const [txnRef, setTxnRef] = useState("");
  const [region, setRegion] = useState("Maharashtra");
  const [attachments, setAttachments] = useState<Array<{ file_id: string; filename: string }>>([]);
  const [uploading, setUploading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submission, setSubmission] = useState<ScamReportCreateResponse | null>(null);
  const [evidencePack, setEvidencePack] = useState<EvidencePack | null>(null);

  const handleUpload = async (file: File | undefined) => {
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await apiFetch<{ file_id: string; filename: string }>(
        "/api/v1/reports/upload-evidence",
        { method: "POST", body: fd }
      );
      setAttachments((prev) => [...prev, res]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload rejected.");
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (moneyLost === null) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await apiFetch<ScamReportCreateResponse>("/api/v1/reports", {
        method: "POST",
        body: JSON.stringify({
          category,
          title: title.trim() || `${category.toUpperCase()} scam report`,
          description: description.trim(),
          scammer_identifier: identifier.trim(),
          money_lost: moneyLost,
          amount_inr: moneyLost && amountInr ? Number(amountInr) : null,
          txn_ref: moneyLost && txnRef ? txnRef.trim() : null,
          region,
          incident_timestamp: new Date().toISOString(),
          attachments,
        }),
      });
      setSubmission(res);
      const pack = await apiFetch<EvidencePack>(
        `/api/v1/reports/${res.report.id}/evidence-pack`
      );
      setEvidencePack(pack);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not submit report.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-12 sm:px-6 lg:px-8">
      <div className="no-print mb-8">
        <h1 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
          Smart Evidence &amp; Complaint Builder
        </h1>
        <p className="mt-2 text-base text-slate-400">
          Guided routing to Sanchar Saathi Chakshu (attempted scams) or a print-ready 1930 /
          cybercrime.gov.in Evidence Pack (when money was debited).
        </p>
      </div>

      {!submission ? (
        <div className="space-y-6">
          <GlassCard className="p-6">
            <h2 className="text-lg font-semibold text-white">
              Step 1: Was money already debited from your account?
            </h2>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <button
                type="button"
                id="report-money-no"
                onClick={() => setMoneyLost(false)}
                className={`rounded-xl border p-5 text-left transition ${
                  moneyLost === false
                    ? "border-amber-500/60 bg-amber-500/12"
                    : "border-white/10 bg-white/[0.03] hover:bg-white/[0.06]"
                }`}
              >
                <div className="text-sm font-bold text-amber-300">No — Attempted Scam</div>
                <p className="mt-1 text-xs text-slate-300">
                  I received a fake SMS, call, or phishing link, but no money left my bank.
                  Routes to Sanchar Saathi Chakshu.
                </p>
              </button>

              <button
                type="button"
                id="report-money-yes"
                onClick={() => setMoneyLost(true)}
                className={`rounded-xl border p-5 text-left transition ${
                  moneyLost === true
                    ? "border-red-500/60 bg-red-500/14"
                    : "border-white/10 bg-white/[0.03] hover:bg-white/[0.06]"
                }`}
              >
                <div className="text-sm font-bold text-red-300">Yes — Money Lost</div>
                <p className="mt-1 text-xs text-slate-300">
                  Funds were already debited via UPI/card/transfer. Builds a ready-to-file
                  1930 &amp; cybercrime.gov.in Evidence Pack.
                </p>
              </button>
            </div>
          </GlassCard>

          {moneyLost !== null && (
            <form onSubmit={handleSubmit}>
              <GlassCard className="space-y-5 p-6">
                <h2 className="text-lg font-semibold text-white">
                  Step 2: Incident Details
                </h2>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Scam Category
                    </label>
                    <select
                      value={category}
                      onChange={(e) => setCategory(e.target.value)}
                      className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 text-sm text-white focus:border-cyan-500/50 focus:outline-none"
                    >
                      <option value="kyc">Fake KYC / Bank Update</option>
                      <option value="digital_arrest">Digital Arrest / Fake Police</option>
                      <option value="electricity">Electricity Bill Scare</option>
                      <option value="ipo">Fake IPO / Stock Group</option>
                      <option value="qr">QR Collect Request Trap</option>
                      <option value="courier">Courier / Customs Call</option>
                      <option value="job">Telegram / Task Scam</option>
                    </select>
                  </div>

                  <div>
                    <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-400">
                      State / City
                    </label>
                    <input
                      type="text"
                      value={region}
                      onChange={(e) => setRegion(e.target.value)}
                      className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 text-sm text-white focus:border-cyan-500/50 focus:outline-none"
                    />
                  </div>
                </div>

                <div>
                  <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Incident Summary Title
                  </label>
                  <input
                    required
                    type="text"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="e.g., Fake HDFC KYC call asking to install AnyDesk"
                    className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-cyan-500/50 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Scammer UPI ID / Phone / URL
                  </label>
                  <input
                    required
                    type="text"
                    value={identifier}
                    onChange={(e) => setIdentifier(e.target.value)}
                    placeholder="e.g., kyc.help@okaxis or +91-98XXXXXXXX"
                    className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 font-mono text-sm text-white placeholder:font-sans placeholder:text-slate-500 focus:border-cyan-500/50 focus:outline-none"
                  />
                </div>

                {moneyLost && (
                  <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                      <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-400">
                        Amount Debited (INR)
                      </label>
                      <input
                        required
                        type="number"
                        min={1}
                        value={amountInr}
                        onChange={(e) => setAmountInr(e.target.value)}
                        placeholder="e.g., 18000"
                        className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 font-mono text-sm text-white focus:border-cyan-500/50 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-400">
                        UPI / Bank UTR Reference
                      </label>
                      <input
                        required
                        type="text"
                        value={txnRef}
                        onChange={(e) => setTxnRef(e.target.value)}
                        placeholder="e.g., 435281992014"
                        className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 font-mono text-sm text-white focus:border-cyan-500/50 focus:outline-none"
                      />
                    </div>
                  </div>
                )}

                <div>
                  <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-400">
                    What Happened?
                  </label>
                  <textarea
                    required
                    minLength={10}
                    rows={3}
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Describe timeline, caller claims, SMS text, and apps mentioned..."
                    className="w-full rounded-xl border border-white/10 bg-[#070B14] px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-cyan-500/50 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Upload Scam Screenshot (PNG / JPG / WEBP — optional)
                  </label>
                  <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-white/15 bg-[#070B14]/60 px-4 py-5 text-sm text-slate-300 transition hover:border-cyan-500/40 hover:text-white">
                    {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
                    <span>Click to attach SMS or transaction screenshot</span>
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      className="sr-only"
                      onChange={(e) => void handleUpload(e.target.files?.[0])}
                    />
                  </label>
                  {attachments.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-2">
                      {attachments.map((a) => (
                        <span
                          key={a.file_id}
                          className="rounded-md bg-emerald-500/12 px-2 py-1 font-mono text-xs text-emerald-300"
                        >
                          Attached: {a.filename}
                        </span>
                      ))}
                    </div>
                  )}
                  <p className="mt-2 flex items-center gap-1.5 text-xs text-emerald-300/90">
                    <Lock className="h-3.5 w-3.5 shrink-0" />
                    Never upload raw Aadhaar, PAN cards, OTP screenshots, or card CVV images.
                  </p>
                </div>

                {error && (
                  <div className="rounded-xl border border-red-500/35 bg-red-500/10 px-4 py-3 text-sm text-red-200">
                    {error}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={submitting}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-cyan-500 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-60"
                >
                  {submitting ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <FileWarning className="h-4 w-4" />
                  )}
                  {moneyLost
                    ? "Generate 1930 / cybercrime.gov.in Evidence Pack"
                    : "Format Sanchar Saathi Chakshu Report"}
                </button>
              </GlassCard>
            </form>
          )}
        </div>
      ) : (
        <div className="space-y-6">
          <div className="print-dossier glass-panel rounded-2xl p-7">
            <div className="flex flex-wrap items-start justify-between gap-4 border-b border-white/10 pb-5">
              <div>
                <StatusBadge
                  tone={submission.recommended_channel === "cybercrime_1930" ? "crimson" : "amber"}
                >
                  <ShieldAlert className="h-3.5 w-3.5" />
                  {submission.recommended_channel === "cybercrime_1930"
                    ? "1930 / CYBERCRIME.GOV.IN DOSSIER"
                    : "SANCHAR SAATHI CHAKSHU REPORT"}
                </StatusBadge>
                <h2 className="mt-3 text-2xl font-bold text-white">
                  {submission.report.title}
                </h2>
                <p className="mt-1 font-mono text-xs text-slate-400">
                  Reference ID: {submission.reference_code}
                </p>
              </div>
              {evidencePack && (
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="no-print inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/[0.06] px-4 py-2 text-sm font-semibold text-white transition hover:bg-white/[0.12]"
                >
                  <Printer className="h-4 w-4" />
                  Download / Print PDF
                </button>
              )}
            </div>

            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <div>
                <div className="text-xs uppercase tracking-wider text-slate-400">
                  Scammer Identifier
                </div>
                <div className="mt-1 font-mono text-sm font-semibold text-red-300">
                  {submission.report.scammer_identifier}
                </div>
              </div>
              <div>
                <div className="text-xs uppercase tracking-wider text-slate-400">
                  Financial Loss
                </div>
                <div className="mt-1 font-mono text-sm font-semibold text-white">
                  {submission.report.money_lost
                    ? formatINR(submission.report.amount_inr || 0)
                    : "₹0 (Attempted Fraud)"}
                </div>
              </div>
              {submission.report.txn_ref && (
                <div>
                  <div className="text-xs uppercase tracking-wider text-slate-400">
                    UTR / Transaction Ref
                  </div>
                  <div className="mt-1 font-mono text-sm text-white">
                    {submission.report.txn_ref}
                  </div>
                </div>
              )}
              <div>
                <div className="text-xs uppercase tracking-wider text-slate-400">Region</div>
                <div className="mt-1 text-sm text-white">{submission.report.region}</div>
              </div>
            </div>

            <div className="mt-5">
              <div className="text-xs uppercase tracking-wider text-slate-400">Description</div>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-200">
                {submission.report.description}
              </p>
            </div>

            <div className="mt-6 rounded-xl border border-white/10 bg-[#070B14]/70 p-4">
              <div className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                Immediate Next Steps
              </div>
              <ul className="mt-2.5 space-y-2">
                {submission.next_steps.map((step, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-slate-200">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                    <span>{step}</span>
                  </li>
                ))}
              </ul>
            </div>

            {evidencePack && (
              <pre className="mt-5 overflow-x-auto rounded-xl border border-white/10 bg-[#070B14] p-4 font-mono text-xs leading-relaxed text-slate-300">
                {evidencePack.formatted_summary_text}
              </pre>
            )}
          </div>

          <div className="no-print flex flex-wrap gap-3">
            <a
              href={submission.portal_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 rounded-xl bg-cyan-500 px-5 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400"
            >
              Open {submission.recommended_channel === "cybercrime_1930" ? "cybercrime.gov.in" : "Sanchar Saathi Chakshu"}
              <ExternalLink className="h-4 w-4" />
            </a>
            <button
              type="button"
              onClick={() => {
                setSubmission(null);
                setEvidencePack(null);
              }}
              className="rounded-xl border border-white/12 px-4 py-2.5 text-sm font-semibold text-slate-200 hover:bg-white/[0.06]"
            >
              Submit Another Report
            </button>
          </div>
        </div>
      )}
    </main>
  );
}

export default function ReportPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <SiteNavbar />
      <Suspense fallback={<div className="flex-1 p-12 text-center text-slate-400">Loading report builder...</div>}>
        <ReportBuilderContent />
      </Suspense>
      <Footer />
    </div>
  );
}
